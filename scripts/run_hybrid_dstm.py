#!/usr/bin/env python3
"""DS-03A: common exact selector, frozen hybrid metrics, same DS-02B scenario."""
import argparse
from contextlib import closing
from itertools import combinations
from pathlib import Path
import sqlite3
import time
import numpy as np
from run_native_dstm import validation,sha,private_write,NQ_SHA
from dstm_simulation import Policy,simulate,aggregate
from benchmark_independent_engines import require,readonly,f32
from bliss_essentia_label_association import guarded_path,stamp,pinned_models
from evaluate_external_human_quality import frozen,read_bound,ARCHIVE,DH_SHA
from evaluate_full_library_baselines import load_manifest,center_unit
from learn_full_library_diagonal import profiles
from evaluate_native_playlists import summarize,norm,check_report,check_playlists,REPORT_SHA

DS04_SHA="edeec28f97ced2a9aebe8f32b1e1eabc70ed0c4eb6add75956d53959750de89e"
METHODS=("U","T","C","CT","H25","H50","CH","E")
POLICY=Policy(target_tracks=50,previous_count=100,no_repeat_artist=8,no_repeat_album=8)

def geometries(x,g,m,p,nq):
    # All embeddings in float64. Euclidean square of concatenated
    # calibrated coordinates equals frozen hybrid pair cost.
    u=x/np.sqrt(p["scales"][0])
    t=x*p["multipliers"]
    c=x*np.asarray(nq["group_contributions"]["configured_static_projection"]["raw_coordinate_multipliers"])/np.sqrt(nq["calibration_scales"]["configured_static_projection"])
    ct=x*np.asarray(nq["group_contributions"]["configured_plus_frozen_a10"]["raw_coordinate_multipliers"])
    e=np.concatenate((g,m),axis=1)/np.sqrt(8*p["scales"][1])
    def blend(a,b,alpha):
        return np.concatenate((np.sqrt(1-alpha)*a,np.sqrt(alpha)*b),axis=1)
    z={"U":u,"T":t,"C":c,"CT":ct,"H25":blend(u,e,.025),"H50":blend(u,e,.05),"CH":blend(c,e,.01),"E":e}
    require(all(v.shape[0]==len(x) and np.isfinite(v).all() for v in z.values()),"invalid_geometry")
    return z

class Selector:
    """One deterministic common selection rule, explicitly NOT native parity."""
    def __init__(self,z,rows):
        self.z=z
        self.keys=[r[1] for r in rows]
        self.index={k:i for i,k in enumerate(self.keys)}
        self.artists=[norm(r[3]) for r in rows]
        self.albums=[(norm(r[5]),norm(r[4]) or norm(r[3])) if norm(r[5]) and (norm(r[4]) or norm(r[3])) else None for r in rows]
        self.titles=[norm(r[2]) for r in rows]
        self.latencies=[]
        require(len(self.index)==len(rows)==len(z),"catalogue_binding")

    def __call__(self,req):
        start=time.perf_counter()
        require(not req.policy.adaptive and req.policy.previous_count>=req.policy.target_tracks,"strict_static_policy")
        seeds=[self.index[k] for k in req.seeds]
        # Mean squared distance to all seeds has the same ordering
        # as squared distance to centroid; no per-seed normalization.
        delta=self.z-self.z[seeds].mean(axis=0)
        costs=np.sum(delta*delta,axis=1)
        order=np.lexsort((np.arange(len(costs)),costs))
        history=[self.index[k] for k in req.previous] # newest first
        used=set(history)|set(seeds)
        titles={self.titles[i] for i in used if self.titles[i] is not None}
        chosen=[]
        for i in order:
            i=int(i)
            if i in used or (self.titles[i] is not None and self.titles[i] in titles):
                continue
            if self.artists[i] is not None and any(self.artists[i]==self.artists[j] for j in history[:req.policy.no_repeat_artist]):
                continue
            if self.albums[i] is not None and any(self.albums[i]==self.albums[j] for j in history[:req.policy.no_repeat_album]):
                continue
            chosen.append(self.keys[i])
            used.add(i)
            if self.titles[i] is not None:
                titles.add(self.titles[i])
            history.insert(0,i)
            if len(chosen)==req.count:
                break
        self.latencies.append((time.perf_counter()-start)*1000)
        return tuple(chosen)

def pair(a,b):
    # Only complete equal-length runs use the fixed-denominator comparison.
    require(len(a)==len(b)==50 and a[:3]==b[:3],"comparison_scope")
    a,b=a[3:],b[3:]
    n=len(set(a)&set(b))
    return {"shared_generated_tracks":n,"generated_overlap":n/47,
            "generated_jaccard":n/(94-n),"same_generated_position_count":sum(x==y for x,y in zip(a,b)),
            "first_divergent_playlist_position":next((i+4 for i,(x,y) in enumerate(zip(a,b)) if x!=y),None)}

def run(bliss,features,manifest,playlist):
    native=read_bound(ARCHIVE/"ds-02b-native.json",REPORT_SHA)
    check_report(native)
    diagnostic=read_bound(ARCHIVE/"ds-04a-diagnostics.json",DS04_SHA)
    require(diagnostic["native_report_sha256"]==REPORT_SHA and diagnostic["source_bytes_unchanged"] is True,"diagnostic_binding")
    rows,seeds,arms,verify,meta=validation(bliss,manifest)
    require(meta["snapshot_sha256"]==native["snapshot_sha256"] and meta["private_manifest_sha256"]==native["private_manifest_sha256"],"native_binding")
    psha=diagnostic["private_playlist_sha256"]
    obj=read_bound(playlist,psha)
    index={r[1]:i for i,r in enumerate(rows)}
    old=check_playlists(obj,native,seeds,set(index))
    split,parts=load_manifest(ARCHIVE/"flr-02.json",manifest)
    v=parts["validation"]
    require([k for k,_ in v]==[r[1] for r in rows],"row_order")
    groups=[g for _,g in v]
    f=guarded_path(features);st=stamp(f);fsha=sha(f)
    require(fsha==split["snapshot_digests"]["essentia"]==diagnostic["snapshot_digests"]["essentia"],"feature_snapshot")
    p=frozen()
    nq=read_bound(ARCHIVE/"nq-03a-static.json",NQ_SHA)
    with closing(readonly(f)) as db:
        require(pinned_models(db,p["pins"],True)==p["models"],"model_binding")
        g,m=profiles(db,v,p["pins"])
    gu,vg=center_unit(g);mu,vm=center_unit(m)
    require((vg&vm).all(),"common_coverage")
    x=np.asarray([[f32(z) for z in r[9:]] for r in rows],dtype=np.float64)
    geo=geometries(x,gu,mu,p,nq)
    def diag(q):
        ix=[index[k] for k in q]
        return summarize(x[ix],gu[ix],mu[ix],[rows[i] for i in ix],[groups[i] for i in ix])
    # Verify existing native diagnostics independently on the same features.
    def difference(a,b):
        if isinstance(a,dict):
            require(set(a)==set(b),"diagnostic_keys")
            return max((difference(v,b[k]) for k,v in a.items()),default=0.)
        if isinstance(a,list):
            require(len(a)==len(b),"diagnostic_length")
            return max((difference(v,w) for v,w in zip(a,b)),default=0.)
        require(type(a) in (float,int) and type(b) in (float,int),"diagnostic_value")
        return abs(a-b)
    replay=max(difference(diag(q),diagnostic["arms"][n]) for n,q in old.items())
    require(replay<=1e-10,"native_diagnostic_replay")
    result={};queues={}
    for name in METHODS:
        reps=[];summaries=[]
        for i in range(2):
            sel=Selector(geo[name],rows)
            r=simulate(seeds,set(index),POLICY,sel)
            reps.append(r)
            summaries.append({**aggregate(r),"mean_request_ms":float(np.mean(sel.latencies)) if sel.latencies else 0.,
                              "max_request_ms":max(sel.latencies,default=0.)})
        require(reps[0]==reps[1],"common_selector_not_reproducible")
        q=list(reps[0].playlist)
        result[name]={"runs":summaries,"exact_queue_replay":True,"diagnostics":diag(q) if len(q)==50 else None}
        queues[name]=q
    complete={n:q for n,q in queues.items() if len(q)==50}
    combined={**{"native_"+n:q for n,q in old.items()},**complete}
    comparisons={a+"__"+b:pair(combined[a],combined[b]) for a,b in combinations(combined,2)}
    verify()
    require(stamp(f)==st and sha(f)==fsha and stamp(f)==st and sha(playlist)==psha,"input_changed")
    report={"schema":"ds03a-common-exact-trajectories-v1","status":"OBSERVED","scope":"one_known_validation_scenario",
        "ds04a_sha256":DS04_SHA,"dh01_sha256":DH_SHA,"nq03a_sha256":NQ_SHA,
        "native_report_sha256":REPORT_SHA,"native_private_playlist_sha256":psha,
        "native_diagnostic_replay_max_abs_error":replay,"snapshot_digests":diagnostic["snapshot_digests"],
        "private_manifest_sha256":meta["private_manifest_sha256"],"model_pins":p["pins"],
        "catalogue_tracks":len(rows),"initial_tracks":3,"target_tracks":50,
        "methods":list(METHODS),"arms":result,"complete_arms":list(complete),"pairwise":comparisons,
        "common_selector":"mean_seed_squared_centroid_strict_sequential_credit_windows_v1",
        "native_selection_parity_claimed":False,"adaptive_simulated":False,"no_repeat_artist":8,"no_repeat_album":8,
        "seed_count":3,"previous_count":100,"refill_threshold":2,"batch_size":5,
        "shuffle":False,"human_quality_evaluated":False,"production_metric_selected":False,
        "test_feature_rows_read":0,"audio_opened":False,"player_commands_sent":False,"source_bytes_unchanged":True}
    private={"schema":"ds03a-private-playlists-v1","scope":"known_validation","seeds":list(seeds),"arms":queues,
             "ds04a_sha256":DS04_SHA,"native_private_playlist_sha256":psha,"snapshot_digests":report["snapshot_digests"]}
    return report,private

def main():
    a=argparse.ArgumentParser(description=__doc__)
    for n in ("bliss-db","essentia-db","private-manifest","native-playlists","private-output","output"):
        a.add_argument("--"+n,type=Path,required=True)
    a.add_argument("--research-only-opt-in",action="store_true")
    p=a.parse_args()
    require(p.research_only_opt_in and p.output.resolve()!=p.private_output.resolve()
            and all(not x.exists() and not x.is_symlink() for x in (p.output,p.private_output)),"explicit_opt_in_new_outputs")
    report,private=run(p.bliss_db,p.essentia_db,p.private_manifest,p.native_playlists)
    private_write(p.private_output,private)
    report["private_playlist_sha256"]=sha(p.private_output)
    private_write(p.output,report)
    print("DS-03A complete arms:",len(report["complete_arms"]),"/",len(METHODS))

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError) as e:
        raise SystemExit("DS-03A refused ("+type(e).__name__+")") from None
