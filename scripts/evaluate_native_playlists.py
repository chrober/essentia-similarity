#!/usr/bin/env python3
"""DS-04A: common-reference metrics on locally retained native playlists."""
import argparse
from collections import Counter
from contextlib import closing
from itertools import combinations
from pathlib import Path
import sqlite3
import numpy as np
from run_native_dstm import validation,sha,REV,ASSETS,private_write
from benchmark_independent_engines import require,readonly,f32
from bliss_essentia_label_association import guarded_path,stamp,pinned_models
from evaluate_external_human_quality import frozen,read_bound,ARCHIVE
from evaluate_full_library_baselines import load_manifest,center_unit
from learn_full_library_diagonal import profiles

REPORT_SHA="bdf78fe5237d789b04d7a2eb1df97240e50d13b290461733fd1e7bd7a2dafec6"
ARMS=("unit_static","frozen_transfer_static","configured_static","configured_adaptive_no_matrix")
METRICS=("bliss_unit_squared","genre_centered_cost","mood_centered_cost","tempo_coordinate_absolute")

def check_report(r):
    require(r["schema"]=="ds02b-native-trajectory-v1" and r["status"]=="OBSERVED"
            and r["scope"]=="known_validation" and r["mixer_revision"]==REV
            and r["binary_sha256"]==ASSETS["win32"][1] and r["catalogue_tracks"]==9754
            and r["initial_tracks"]==3 and r["target_tracks"]==50
            and r["all_targets_reached"] is True and r["all_exact_queue_replays"] is True
            and r["private_playlists_written"] is True and r["source_bytes_unchanged"] is True
            and r["test_feature_rows_read"]==0 and set(r["arms"])==set(ARMS),"native_report_contract")
    for n in ARMS:
        a=r["arms"][n]
        require(a["exact_queue_replay"] is True and a["same_playlist_order"] is True and len(a["runs"])==2,"native_replay")
        for run in a["runs"]:
            require(run["status"]=="TARGET_REACHED" and run["playlist_tracks"]==50
                    and run["appended_tracks"]==47 and run["refill_requests"]==10
                    and run["discarded_duplicates"]==0,"native_run_contract")

def check_playlists(obj,r,seeds,eligible):
    require(isinstance(obj,dict) and set(obj)=={"schema","scope","mixer_revision","snapshot_sha256","seeds","arms"}
            and obj["schema"]=="ds02b-private-playlists-v1" and obj["scope"]=="known_validation"
            and obj["mixer_revision"]==REV and obj["snapshot_sha256"]==r["snapshot_sha256"]
            and obj["seeds"]==list(seeds) and set(obj["arms"])==set(ARMS),"playlist_contract")
    out={}
    for n in ARMS:
        pair=obj["arms"][n]
        require(isinstance(pair,list) and len(pair)==2 and pair[0]==pair[1],"playlist_replay")
        q=pair[0]
        require(isinstance(q,list) and len(q)==50 and all(isinstance(k,str) and k in eligible for k in q)
                and len(set(q))==50 and q[:3]==list(seeds),"playlist_membership")
        out[n]=q
    return out

def distances(x,g,m,y,h,n):
    # All arguments support broadcasting; both heads are centered unit vectors.
    return {"bliss_unit_squared":np.sum((x-y)**2,axis=-1),
            "genre_centered_cost":np.sum((g-h)**2,axis=-1)/4,
            "mood_centered_cost":np.sum((m-n)**2,axis=-1)/4,
            "tempo_coordinate_absolute":np.abs(x[...,0]-y[...,0])}

def stats(v):
    v=np.asarray(v,dtype=np.float64)
    require(v.size>0 and np.isfinite(v).all(),"invalid_distance")
    return {"mean":float(v.mean()),"median":float(np.median(v)),
            "p90":float(np.quantile(v,.9)),"max":float(v.max())}

def norm(v):
    return v.strip().casefold() if isinstance(v,str) and v.strip() else None

def identity_stats(values,seed_count=3,window=8):
    counts=Counter(v for v in values[seed_count:] if v is not None)
    known=sum(counts.values())
    repeats=0
    for i in range(seed_count,len(values)):
        v=values[i]
        if v is not None and v in values[max(0,i-window):i]:
            repeats+=1
    return {"known_generated":known,"missing_generated":len(values)-seed_count-known,
            "unique_generated":len(counts),"max_generated_per_identity":max(counts.values(),default=0),
            "repeat_within_previous_8":repeats}

def summarize(x,g,m,meta,groups):
    require(len(x)==len(g)==len(m)==len(meta)==len(groups)==50,"playlist_length")
    # Include the first transition from the seed prefix, not its internal edges.
    adjacent=distances(x[3:],g[3:],m[3:],x[2:-1],g[2:-1],m[2:-1])
    drift=distances(x[3:,None,:],g[3:,None,:],m[3:,None,:],x[None,:3,:],g[None,:3,:],m[None,:3,:])
    drift={k:v.mean(axis=1) for k,v in drift.items()}
    blocks=[]
    for start in range(0,47,10):
        end=min(start+10,47)
        blocks.append({"generated_first":start+1,"generated_last":end,"tracks":end-start,
                       "adjacent_mean":{k:float(v[start:end].mean()) for k,v in adjacent.items()},
                       "initial_seed_mean":{k:float(v[start:end].mean()) for k,v in drift.items()}})
    artists=[norm(row[3]) for row in meta]
    albums=[]
    for row in meta:
        title=norm(row[5]); credit=norm(row[4]) or norm(row[3])
        albums.append((title,credit) if title is not None and credit is not None else None)
    durations=[row[7] for row in meta[3:] if row[7] is not None and row[7]>0]
    return {"generated_tracks":47,"adjacent":{k:stats(v) for k,v in adjacent.items()},
            "initial_seed_distance":{k:stats(v) for k,v in drift.items()},
            "blocks":blocks,"artist_credit":identity_stats(artists),"album_credit":identity_stats(albums),
            "conservative_identity_group":identity_stats(groups),
            "duration_known_generated":len(durations),"duration_seconds_known_generated":sum(durations)}

def compare(queues):
    out={}
    for a,b in combinations(ARMS,2):
        x,y=queues[a][3:],queues[b][3:]
        same=len(set(x)&set(y))
        out[a+"__"+b]={"shared_generated_tracks":same,"generated_overlap":same/47,
                       "generated_jaccard":same/(94-same),
                       "same_generated_position_count":sum(i==j for i,j in zip(x,y)),
                       "first_divergent_playlist_position":next((i+4 for i,(u,v) in enumerate(zip(x,y)) if u!=v),None)}
    return out

def run(bliss,features,manifest,playlist):
    report=read_bound(ARCHIVE/"ds-02b-native.json",REPORT_SHA)
    check_report(report)
    rows,seeds,arms,verify,meta=validation(bliss,manifest)
    require(meta["snapshot_sha256"]==report["snapshot_sha256"] and meta["private_manifest_sha256"]==report["private_manifest_sha256"],"report_binding")
    for n in ARMS:
        require(report["arms"][n]["startup_coordinate_multipliers"]==arms[n][0],"weight_binding")
    psha=sha(playlist)
    obj=read_bound(playlist,psha)
    lookup={r[1]:r for r in rows}
    queues=check_playlists(obj,report,seeds,set(lookup))
    split,parts=load_manifest(ARCHIVE/"flr-02.json",manifest)
    group=dict(parts["validation"])
    keys=sorted({k for q in queues.values() for k in q})
    p=guarded_path(features)
    st=stamp(p); fsha=sha(p)
    require(fsha==split["snapshot_digests"]["essentia"],"feature_snapshot")
    panel=frozen()
    with closing(readonly(p)) as db:
        require(pinned_models(db,panel["pins"],True)==panel["models"],"model_binding")
        g,m=profiles(db,[(k,group[k]) for k in keys],panel["pins"])
    gu,vg=center_unit(g);mu,vm=center_unit(m)
    require((vg&vm).all(),"common_coverage")
    index={k:i for i,k in enumerate(keys)}
    result={}
    for name,q in queues.items():
        rr=[lookup[k] for k in q]
        ix=[index[k] for k in q]
        x=np.asarray([[f32(v) for v in row[9:]] for row in rr],dtype=np.float64)
        result[name]=summarize(x,gu[ix],mu[ix],rr,[group[k] for k in q])
    verify()
    require(stamp(p)==st and sha(p)==fsha and stamp(p)==st and sha(playlist)==psha,"input_changed")
    return {"schema":"ds04a-native-playlist-diagnostics-v1","status":"OBSERVED",
            "scope":"one_known_validation_scenario","native_report_sha256":REPORT_SHA,
            "private_playlist_sha256":psha,"snapshot_digests":{"bliss":meta["snapshot_sha256"],"essentia":fsha},
            "private_manifest_sha256":meta["private_manifest_sha256"],"model_pins":panel["pins"],
            "unique_playlist_tracks":len(keys),"initial_tracks":3,"generated_tracks_per_arm":47,
            "arms":result,"pairwise":compare(queues),"repeated_runs_counted_once":True,
            "private_playlist_origin_cryptographically_bound_to_original_run":False,
            "human_quality_evaluated":False,"production_metric_selected":False,
            "test_feature_rows_read":0,"audio_opened":False,"player_commands_sent":False,
            "source_bytes_unchanged":True}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("bliss-db","essentia-db","private-manifest","private-playlists","output"):
        p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--research-only-opt-in",action="store_true")
    a=p.parse_args()
    require(a.research_only_opt_in and not a.output.exists() and not a.output.is_symlink(),"explicit_opt_in_new_output")
    r=run(a.bliss_db,a.essentia_db,a.private_manifest,a.private_playlists)
    private_write(a.output,r)
    print("DS-04A aggregate saved; no human quality claim")

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError) as e:
        raise SystemExit("DS-04A refused ("+type(e).__name__+")") from None
