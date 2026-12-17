#!/usr/bin/env python3
"""DS-02B: isolated released native Bliss mixer, synthetic or validation-only."""
import argparse
from collections import Counter
from contextlib import closing
from dataclasses import replace
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import random
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time

from dstm_simulation import Policy, simulate, aggregate, native_response, key_ok, require

REV="bac57fb1bfb94bfb6a415e9938db22b00e74e7a3"
TAG="v0.11.9"
ASSETS={
    "win32":("bliss-mixer-windows.exe","7cb2aa4c4098de767d0e004d13654cce57e7121994a09b11bf5096f7e7854e13"),
    "linux":("bliss-mixer-x86_64-linux","cd74fed861e0c848f4e16e0e50544d1f14b9b449570f35e2d9e7c9015028db7f"),
}
COLUMNS=("Tempo","Zcr","MeanSpectralCentroid","StdDevSpectralCentroid","MeanSpectralRolloff",
         "StdDevSpectralRolloff","MeanSpectralFlatness","StdDevSpectralFlatness",
         "MeanLoudness","StdDevLoudness",*("Chroma"+str(i) for i in range(1,14)))
META=("File","Title","Artist","AlbumArtist","Album","Genre","Duration","Ignore")
ROOT=Path(__file__).resolve().parents[1]
SEED=20261217
CAP=1024*1024
SPLIT_SHA="5691b532d14de7d390486379f26d17cca36ba498d3541e7c16c7b9a2728a9fb3"
NQ_SHA="b855c832e4e587bfb4c4630481473468cb390a744341311f59f1453fa63b1586"

def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def verified_binary(p):
    require(sys.platform in ASSETS,"unsupported_platform")
    p=Path(p).absolute()
    name,digest=ASSETS[sys.platform]
    require(p.name==name and p.is_file() and not p.is_symlink() and sha(p)==digest,"binary_digest")
    return p.resolve(),digest

def private_write(p,obj):
    data=(json.dumps(obj,indent=2,ensure_ascii=True,allow_nan=False)+"\n").encode("utf-8")
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:
        f.write(data)

def make_db(path,rows):
    # Minimal native-compatible projection; no triggers/views or other tables.
    cols="File TEXT NOT NULL UNIQUE COLLATE BINARY, Title TEXT, Artist TEXT, AlbumArtist TEXT, Album TEXT, Genre TEXT NOT NULL, Duration INTEGER, Ignore INTEGER"
    cols+=","+",".join('"'+n+'" REAL NOT NULL' for n in COLUMNS)
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE TracksV2("+cols+")")
        db.executemany("INSERT INTO TracksV2(rowid,"+",".join(META+COLUMNS)+") VALUES ("+
                       ",".join("?" for _ in range(1+len(META+COLUMNS)))+")",rows)
        db.commit()

def fixture():
    rng=random.Random(SEED)
    rows=[]
    for i in range(5200):
        k="synthetic-"+str(i)
        x=[rng.uniform(-.75,.75) for _ in COLUMNS]
        rows.append((i+1,k,"title-"+str(i),"artist-"+str(i//3),"artist-"+str(i//3),
                     "album-"+str(i//2),"fixture",180,0,*x))
    return rows,("synthetic-0","synthetic-3","synthetic-6"),{
        "unit_static":([1.]*23,False),
        "weighted_static":([.7+1.3*i/22 for i in range(23)],False),
        "configured_static":([5.208333333333333]+[.8333333333333334]*7+[.3472222222222222]*2+[.89546783625731]*13,False),
        "configured_adaptive_no_matrix":([5.208333333333333]+[.8333333333333334]*7+[.3472222222222222]*2+[.89546783625731]*13,True),
    }

def validation(bliss,manifest):
    # Imports only for real snapshots. No external feature rows required.
    import numpy as np
    from benchmark_independent_engines import readonly,BLISS_COLUMNS,f32,valid_number
    from bliss_essentia_label_association import guarded_path,stamp
    from evaluate_full_library_baselines import load_manifest
    from evaluate_external_human_quality import frozen,read_bound,ARCHIVE
    require(tuple(BLISS_COLUMNS)==COLUMNS,"feature_order")
    split=ARCHIVE/"flr-02.json"
    require(sha(split)==SPLIT_SHA,"split_digest")
    r,parts=load_manifest(split,manifest)
    p=guarded_path(bliss)
    before=stamp(p)
    digest=sha(p)
    require(digest==r["snapshot_digests"]["bliss"],"source_digest")
    v=parts["validation"]
    require(len(v)==9754 and len({g for _,g in v})==280,"validation_scope")
    rows=[]
    null_genre=0
    sql="SELECT rowid,"+",".join('"'+x+'"' for x in META+COLUMNS)+" FROM TracksV2 WHERE File=? COLLATE BINARY"
    with closing(readonly(p)) as db:
        for k,g in v:
            hit=db.execute(sql,(k,)).fetchmany(2)
            require(len(hit)==1,"missing_or_duplicate_key")
            row=list(hit[0])
            require(type(row[0]) is int and row[0]>0 and row[1]==k and key_ok(k)
                    and row[8]!=1 and all(x is None or isinstance(x,str) for x in row[2:7])
                    and (row[7] is None or type(row[7]) is int and 0<=row[7]<=4294967295)
                    and all(valid_number(x) for x in row[9:]),"invalid_native_projection")
            # Native get_all_genres unwraps NULL; missing genre means empty genre.
            if row[6] is None:
                row[6]=""
                null_genre+=1
            require(all(math.isfinite(f32(x)) for x in row[9:]),"invalid_f32")
            rows.append(tuple(row))
    # One coherent initial triple, chosen before comparing arms:
    # group-uniform anchor, then nearest unit-Bliss members of distinct groups.
    rng=random.Random(SEED)
    gs=sorted({g for _,g in v})
    ag=rng.choice(gs)
    i=rng.choice([j for j,(_,g) in enumerate(v) if g==ag])
    x=np.asarray([[f32(z) for z in row[9:]] for row in rows],dtype=np.float64)
    cost=((x-x[i])**2).sum(axis=1)
    order=np.lexsort((np.arange(len(v)),cost))
    chosen=[i]; used={ag}
    for j in order:
        if v[j][1] not in used:
            used.add(v[j][1])
            chosen.append(int(j))
            if len(chosen)==3:
                break
    require(len(chosen)==3,"initial_seed_count")
    nq=read_bound(ARCHIVE/"nq-03a-static.json",NQ_SHA)
    require(nq["snapshot_digests"]==r["snapshot_digests"] and nq["private_manifest_sha256"]==r["private_manifest_sha256"],"nq_binding")
    cfg=nq["group_contributions"]["configured_static_projection"]["raw_coordinate_multipliers"]
    panel=frozen()
    arms={"unit_static":([1.]*23,False),
          "frozen_transfer_static":(panel["multipliers"].tolist(),False),
          "configured_static":(cfg,False),"configured_adaptive_no_matrix":(cfg,True)}
    def verify():
        require(stamp(p)==before and sha(p)==digest and stamp(p)==before
                and sha(Path(manifest))==r["private_manifest_sha256"],"source_changed")
    verify()
    return rows,tuple(v[j][0] for j in chosen),arms,verify,{"null_genre_normalized":null_genre,"snapshot_sha256":digest,
        "private_manifest_sha256":r["private_manifest_sha256"],"validation_groups":280}

class Native:
    def __init__(self,binary,db,weights,work):
        require(len(weights)==23 and all(math.isfinite(w) and 0<w<=1000 for w in weights),"invalid_weights")
        self.binary=binary;self.db=db;self.work=work
        self.proc=None
        self.algorithms=Counter()
        self.latencies=[]
        self.weights=weights

    def request(self,method,path,body=None,timeout=30):
        require((method,path) in (("GET","/api/ready"),("POST","/api/mix")),"rpc_not_allowed")
        require(self.proc is not None and self.proc.poll() is None,"native_exited")
        c=http.client.HTTPConnection("127.0.0.1",self.port,timeout=timeout)
        try:
            headers={"Content-Type":"application/json"} if body is not None else {}
            c.request(method,path,body=body,headers=headers)
            r=c.getresponse()
            raw=r.read(CAP+1)
            require(r.status==200 and len(raw)<=CAP,"native_http_response")
            debug=r.getheader("X-Bliss-Debug")
        finally:
            c.close()
        require(self.proc.poll() is None,"native_exited")
        return raw,debug

    def start(self):
        require(self.proc is None,"native_already_started")
        # No --lms, --upload or --matrix. Explicit loopback only.
        with socket.socket() as s:
            s.bind(("127.0.0.1",0))
            self.port=s.getsockname()[1]
        args=[str(self.binary),"--db",str(self.db),"--address","127.0.0.1","--port",str(self.port),
              "--logging","error","--weights",",".join(format(w,".17g") for w in self.weights)]
        self.proc=subprocess.Popen(args,cwd=self.work,stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        until=time.monotonic()+45
        while time.monotonic()<until:
            require(self.proc.poll() is None,"native_start_failed")
            try:
                raw,_=self.request("GET","/api/ready",timeout=.5)
                require(raw==b"1","invalid_readiness")
                time.sleep(.15)
                require(self.proc.poll() is None,"native_start_failed")
                return
            except (OSError,http.client.HTTPException):
                time.sleep(.1)
        raise ValueError("native_readiness_timeout")

    def __call__(self,req):
        start=time.perf_counter()
        raw,debug=self.request("POST","/api/mix",json.dumps(req.native_payload(),allow_nan=False))
        result=native_response(json.loads(raw),req.count)
        self.latencies.append((time.perf_counter()-start)*1000)
        if debug is not None:
            v=json.loads(debug)
            require(isinstance(v,dict) and v.get("algorithm") in ("variance-based","learned-matrix")
                    and v.get("num_seeds")==len(req.seeds),"unexpected_adaptive_debug")
            self.algorithms[v["algorithm"]]+=1
        else:
            self.algorithms["no_adaptive_debug"]+=1
        return result

    def stop(self):
        if self.proc is None:
            return
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=10)
        require(self.proc.poll() is not None,"native_not_reaped")

def run(binary,rows,seeds,arms,target):
    eligible={row[1] for row in rows}
    require(len(eligible)==len(rows),"duplicate_catalogue")
    work=Path(tempfile.mkdtemp(prefix="essentia-ds02b-")).resolve()
    instances=[]
    result={};private={}
    try:
        # Keep a canonical private projection; each process gets an independent copy.
        db=work/"projection.db"
        make_db(db,rows)
        original=sha(db)
        for name,(weights,adaptive) in arms.items():
            runs=[]; summaries=[]
            p=Policy(target_tracks=target,adaptive=adaptive,previous_count=100,
                     no_repeat_artist=8,no_repeat_album=8)
            for repeat in range(2):
                copy=work/(name+"-"+str(repeat)+".db")
                shutil.copyfile(db,copy)
                require(sha(copy)==original,"projection_copy_digest")
                n=Native(binary,copy,weights,work);instances.append(n)
                try:
                    n.start()
                    r=simulate(seeds,eligible,p,n)
                finally:
                    n.stop()
                require(sha(copy)==original,"native_projection_changed")
                require(all(not Path(str(copy)+s).exists() for s in ("-wal","-shm","-journal")),"native_companion_present")
                require(sum(n.algorithms.values())==len(r.refills),"debug_count")
                if adaptive:
                    require(n.algorithms.get("variance-based",0)==len(r.refills),"adaptive_matrix_not_observed")
                else:
                    require(n.algorithms.get("no_adaptive_debug",0)==len(r.refills),"unexpected_adaptive_mode")
                runs.append(r)
                summaries.append({**aggregate(r),"native_algorithm_counts":dict(n.algorithms),
                                  "mean_request_ms":round(sum(n.latencies)/max(1,len(n.latencies)),3),
                                  "max_request_ms":round(max(n.latencies,default=0),3)})
                copy.unlink()
            result[name]={"runs":summaries,"exact_queue_replay":runs[0]==runs[1],
                          "same_playlist_order":runs[0].playlist==runs[1].playlist,
                          "startup_coordinate_multipliers":weights}
            private[name]=[list(r.playlist) for r in runs]
        require(sha(db)==original,"projection_changed")
    finally:
        # Never remove the private working directory while a child may still use it.
        for n in instances:
            n.stop()
        require(all(n.proc is None or n.proc.poll() is not None for n in instances),"native_not_reaped")
        shutil.rmtree(work)
    return result,private

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--binary",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--synthetic",action="store_true")
    p.add_argument("--bliss-db",type=Path)
    p.add_argument("--private-manifest",type=Path)
    p.add_argument("--private-playlists",type=Path)
    p.add_argument("--real-validation-opt-in",action="store_true")
    a=p.parse_args()
    require(not a.output.exists() and not a.output.is_symlink(),"output_must_be_new")
    binary,digest=verified_binary(a.binary)
    if a.synthetic:
        require(not any((a.bliss_db,a.private_manifest,a.private_playlists,a.real_validation_opt_in)),"synthetic_inputs")
        rows,seeds,arms=fixture()
        verify=lambda:None
        meta={};target=30
    else:
        require(a.real_validation_opt_in and a.bliss_db and a.private_manifest,"explicit_validation_inputs")
        if a.private_playlists:
            require(a.private_playlists.absolute()!=a.output.absolute() and not a.private_playlists.exists()
                    and not a.private_playlists.is_symlink(),"private_output_must_be_new")
        rows,seeds,arms,verify,meta=validation(a.bliss_db,a.private_manifest)
        target=50
    result,private=run(binary,rows,seeds,arms,target)
    verify()
    require(sha(binary)==digest,"binary_changed")
    complete=all(r["status"]=="TARGET_REACHED" for a in result.values() for r in a["runs"])
    replay=all(a["exact_queue_replay"] for a in result.values())
    report={"schema":"ds02b-native-trajectory-v1","status":"OBSERVED","scope":"synthetic" if a.synthetic else "known_validation",
            "mixer_release":TAG,"mixer_revision":REV,"binary_sha256":digest,"seed":SEED,
            "catalogue_tracks":len(rows),"initial_tracks":len(seeds),"target_tracks":target,"arms":result,
            "all_targets_reached":complete,"all_exact_queue_replays":replay,
            "no_repeat_artist":8,"no_repeat_album":8,"previous_count":100,
            "seed_count":3,"refill_threshold":2,"batch_size":5,"shuffle":False,
            "matrix_loaded":False,"guidance_enabled":False,"live_dstm_parity_verified":False,
            "test_feature_rows_read":0,"audio_opened":False,"player_commands_sent":False,
            "temporary_processes_reaped":True,"projection_bytes_unchanged":True,
            "source_bytes_unchanged":True,"private_playlists_written":bool(a.private_playlists),**meta}
    if a.synthetic:
        require(complete and replay,"synthetic_trajectory_qualification")
    if a.private_playlists:
        private_write(a.private_playlists,{"schema":"ds02b-private-playlists-v1","scope":"known_validation",
            "mixer_revision":REV,"snapshot_sha256":meta["snapshot_sha256"],"seeds":list(seeds),"arms":private})
    private_write(a.output,report)
    print("DS-02B",report["scope"],"targets:",complete,"exact replay:",replay)

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,http.client.HTTPException,subprocess.SubprocessError) as e:
        # No private paths, request/response bodies or library keys on stdout.
        print("DS-02B refused ("+type(e).__name__+")",file=sys.stderr)
        sys.exit(1)
