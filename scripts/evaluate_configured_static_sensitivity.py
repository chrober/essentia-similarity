#!/usr/bin/env python3
"""NQ-03A: retrospective static configured geometry sensitivity; no live mixer."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import time
import numpy as np
from benchmark_independent_engines import require, read_json, file_digest, readonly, BLISS_COLUMNS
from bliss_essentia_label_association import guarded_path, stamp, pinned_models, HEADS
from prepare_full_library_split import write_new, encoded
from evaluate_full_library_baselines import load_manifest, bliss_matrix, fit_scaling, evaluate, METHODS, KS
from learn_full_library_diagonal import compare_prior, profiles, ARMS
from learn_full_library_scatter import DIAG_SHA
from full_library_blend_geometry import mean_pair_squared_distance
from evaluate_full_library_blends import overlap, RAW, TEACHER

VERSION="nq03a-configured-static-sensitivity-v1"
OBS_SHA="967053e026a9b5d17d5d05a28ed4dd0d7c763ef0d96daed4a4cb5c9ff2645fca"
BLEND_SHA="8732cb510447f88c54ba14c59913f03f683bcdf430f746915a947ddf067f55a5"
WINNER="blend_diagonal_track_weighted_a50"
CONFIG="configured_static_projection"
ALPHAS=(.10,.25,.50)
GROUPS=(("tempo",0,1),("timbre",1,8),("loudness",8,10),("chroma",10,23))

def configured_weights(o):
    require(o["schema"]=="nq02c-lyrion-preferences-v1" and o["status"]=="OBSERVED"
            and o["two_consecutive_snapshots_agree"] is True
            and o["mutation_commands_sent"] is False
            and o["source_projection_revision"]=="c8f4b5556e52f7099f56eedd053e765a9adea7ff",
            "observation_binding")
    p=o["preferences"]
    v=[p["weight_"+n] for n,_,_ in GROUPS]
    require(all(type(x) is int and x>0 for x in v),"unknown_group_weights")
    w=np.repeat([100*x/(sum(v)*d) for x,d in zip(v,(4,30,9,57))],(1,7,2,13))
    require(np.allclose(w,o["source_projection_coordinate_multipliers"],rtol=0,atol=1e-14),
            "configured_weight_replay")
    return w

def geometry(cal,sd,w,t):
    # All matrices below are in TRAIN-standardized coordinates.
    sd,w,t=np.asarray(sd),np.asarray(w),np.asarray(t)
    require(sd.shape==w.shape==(23,) and t.shape==(23,23)
            and np.isfinite(sd).all() and np.isfinite(w).all() and np.isfinite(t).all()
            and (sd>0).all() and (w>0).all() and (np.diag(t)>0).all()
            and np.array_equal(t,np.diag(np.diag(t))),"invalid_configured_geometry")
    a=sd*w
    b=np.diag(t)
    raw=mean_pair_squared_distance(cal*w)
    learned=mean_pair_squared_distance(cal*(b/sd))
    factors={WINNER:t,CONFIG:np.diag(a)}
    for alpha in ALPHAS:
        factors["configured_plus_frozen_a"+str(round(100*alpha))]=np.diag(
            np.sqrt((1-alpha)*a*a/raw+alpha*b*b/learned))
    # Exact expected squared-distance contributions on the calibration pool,
    # distinct unordered track pairs (not local neighbors, not adaptive).
    variance=2*np.var(cal,axis=0,ddof=1)
    contributions={}
    for name,q in {RAW:np.eye(23)*sd,**factors}.items():
        coeff=(np.diag(q)/sd)**2
        mass=variance*coeff
        require(np.isfinite(mass).all() and mass.sum()>0,"invalid_contribution")
        contributions[name]={"coefficient_share":{g:float(coeff[i:j].sum()/coeff.sum()) for g,i,j in GROUPS},
            "calibration_mean_squared_distance_share":{g:float(mass[i:j].sum()/mass.sum()) for g,i,j in GROUPS},
            "raw_coordinate_multipliers":(np.diag(q)/sd).tolist()}
    return factors,{CONFIG:raw,WINNER:learned},contributions

def replay_shared(result,prior,methods):
    # FLR-06 stored all pure-control pairs, and selected references for blends.
    # Replay every archived pair whose two endpoints are present here.
    import copy
    reduced=copy.deepcopy(prior)
    for s in reduced["scopes"].values():
        s["overlap"]={k:v for k,v in s["overlap"].items() if set(k.split("__"))<=set(methods)}
        s["same_group_neighbor_fraction_query_macro"]={
            k:v for k,v in s["same_group_neighbor_fraction_query_macro"].items() if k in methods}
    counts={k:len(v["overlap"]) for k,v in reduced["scopes"].items()}
    require(all(n>=10 for n in counts.values()),"missing_replay_pairs")
    return compare_prior(result,reduced),counts

def run(bliss,feature,identity,library,association,split,manifest,diagonal,blend,observation):
    start=time.perf_counter()
    report_paths=(diagonal,blend,observation)
    expected=(DIAG_SHA,BLEND_SHA,OBS_SHA)
    require(tuple(file_digest(p).hex() for p in report_paths)==expected,"archived_report_digest")
    d,b,o=(read_json(p,4*1024**2) for p in report_paths)
    w=configured_weights(o)
    r,parts=load_manifest(split,manifest)
    require(b["schema"]=="wp3-flr06-calibrated-blends-v1" and b["status"]=="PASS"
            and b["flr04_report_sha256"]==DIAG_SHA and b["test_feature_rows_read"]==0
            and b["flr07_provisional_shortlist"]["bliss_only"]==WINNER,"frozen_blend_binding")
    require(d["schema"]=="wp3-flr04-diagonal-ranking-v1" and d["status"]=="PASS","diagonal_binding")
    for p in (d,b):
        require(p["split_report_sha256"]==file_digest(split).hex()
                and p["private_manifest_sha256"]==r["private_manifest_sha256"]
                and p["snapshot_digests"]==r["snapshot_digests"]
                and p["feature_columns"]==list(BLISS_COLUMNS),"prior_binding")
    paths=[guarded_path(p) for p in (bliss,feature,identity,library)]
    require(not any(a.samefile(c) for i,a in enumerate(paths) for c in paths[i+1:]),"distinct_sources")
    before=[stamp(p) for p in paths]
    digests={k:file_digest(p).hex() for k,p in zip(("bliss","essentia","identity","library"),paths)}
    require(digests==r["snapshot_digests"],"source_digest")
    assoc=read_json(association,4*1024**2)
    require(assoc["schema"]=="bliss-essentia-label-association-v1" and assoc["status"]=="PASS"
            and assoc["snapshot_digests"]=={k:digests[k] for k in ("bliss","essentia")},"association_binding")
    pins={name:assoc["models"][name]["model_key"] for name,_,_ in HEADS}
    require(pins==b["model_pins"]==d["model_pins"],"model_binding")
    tr,ca,va=parts["train"],parts["calibration"],parts["validation"]
    print("Read training Bliss for scaling, calibration Bliss for scales, validation Bliss and teacher",flush=True)
    with closing(readonly(paths[0])) as db:
        train=bliss_matrix(db,tr)
        cal=bliss_matrix(db,ca)
        val=bliss_matrix(db,va)
    with closing(readonly(paths[1])) as db:
        require(pinned_models(db,pins,True)==assoc["models"],"model_binding")
        vg,vm=profiles(db,va,pins)
    mu,sd=fit_scaling(train)
    require(all(np.array_equal(mu,p["training_mean"]) and np.array_equal(sd,p["training_std"]) for p in (d,b)),
            "training_scaling_replay")
    diag={n:np.asarray(d["models"][n]["standardized_squared_coordinate_weights"],dtype=np.float64) for n in ARMS}
    t=np.asarray(b["blend_models"][WINNER]["standardized_transform"],dtype=np.float64)
    factors,scales,contributions=geometry(cal,sd,w,t)
    methods=METHODS+ARMS+tuple(factors)
    print("Retrospective validation retrieval:",len(methods),"static methods",flush=True)
    result=evaluate(train,val,vg,vm,[g for _,g in va],extra_weights=diag,extra_transforms=factors)
    require(result["common_geometry_valid"]==len(va),"validation_coverage")
    for scope in result["scopes"].values():
        require(scope["queries"]==len(va) and scope["query_groups"]==len({g for _,g in va}),"validation_query_coverage")
    err,counts=replay_shared(result,b,methods)
    primary={}
    for name in (RAW,WINNER,*[n for n in factors if n!=WINNER]):
        primary[name]={"teacher_overlap":overlap(result,name,TEACHER),
                       "configured_static_retention":1. if name==CONFIG else overlap(result,name,CONFIG),
                       "unit_static_retention":1. if name==RAW else overlap(result,name,RAW)}
    for p,st,digest in zip(paths,before,digests.values()):
        require(stamp(p)==st and file_digest(p).hex()==digest and stamp(p)==st,"source_changed")
    require(tuple(file_digest(p).hex() for p in report_paths)==expected
            and file_digest(manifest).hex()==r["private_manifest_sha256"]
            and file_digest(split).hex()==b["split_report_sha256"],"research_input_changed")
    return {"schema":VERSION,"status":"PASS","exploratory_post_flr07":True,
            "observation_sha256":OBS_SHA,"flr06_report_sha256":BLEND_SHA,
            "flr04_report_sha256":DIAG_SHA,"flr06_shared_replay_max_abs_error":err,"flr06_shared_pair_counts":counts,
            "split_report_sha256":b["split_report_sha256"],"private_manifest_sha256":r["private_manifest_sha256"],
            "snapshot_digests":digests,"model_pins":pins,"feature_columns":list(BLISS_COLUMNS),
            "preferences":o["preferences"],"calibration_tracks":len(ca),"calibration_scales":scales,
            "group_contributions":contributions,"alphas":list(ALPHAS),"methods":list(methods),"top_k":list(KS),
            "primary_endpoints":primary,"adaptive_weights_simulated":False,"native_retrieval_executed":False,
            "effective_request_metric_verified":False,"test_feature_rows_read":0,"model_refitted":False,
            "production_metric_selected":False,"human_quality_evaluated":False,"source_bytes_unchanged":True,
            "numpy_version":np.__version__,"elapsed_seconds":round(time.perf_counter()-start,3),**result}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("bliss-db","feature-db","repeat-identity-db","lyrion-library-db","association-report",
                 "split-report","private-manifest","diagonal-report","blend-report","observation-report","output"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--closed-snapshots-opt-in",action="store_true")
    p.add_argument("--research-only-opt-in",action="store_true")
    a=p.parse_args()
    if not(a.closed_snapshots_opt_in and a.research_only_opt_in):
        p.error("closed snapshots and research-only opt-in required")
    try:
        require(not a.output.exists() and not a.output.is_symlink(),"output_must_be_new")
        result=run(a.bliss_db,a.feature_db,a.repeat_identity_db,a.lyrion_library_db,a.association_report,
                   a.split_report,a.private_manifest,a.diagonal_report,a.blend_report,a.observation_report)
        write_new(a.output,encoded(result))
        print("PASS: retrospective static sensitivity report; no native or production qualification",flush=True)
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError,np.linalg.LinAlgError) as e:
        code=str(e) if isinstance(e,ValueError) and str(e).replace("_","").isalnum() and len(str(e))<100 else type(e).__name__
        raise SystemExit("NQ-03A refused ("+code+")") from None
if __name__=="__main__":
    main()
