#!/usr/bin/env python3
"""DH-01: exploratory small-alpha direct hybrid, validation only."""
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
from full_library_blend_geometry import mean_pair_squared_distance, teacher_coordinates
from evaluate_full_library_blends import overlap, RAW, TEACHER
from evaluate_configured_static_sensitivity import (OBS_SHA, BLEND_SHA, WINNER, CONFIG,
    configured_weights, geometry, replay_shared)

VERSION="dh01-small-alpha-direct-hybrid-v1"
NQ_SHA="b855c832e4e587bfb4c4630481473468cb390a744341311f59f1453fa63b1586"
ALPHAS=(.01,.025,.05,.10)

def build_direct_grid(cal,mu,sd,w,cg,cm,old_scales,prior_scales):
    # Reproduce the original FLR-06 numerical calibration convention for unit.
    z=(cal-mu)/sd
    scales={RAW:mean_pair_squared_distance(z*sd),
            CONFIG:mean_pair_squared_distance(cal*w),
            TEACHER:mean_pair_squared_distance(teacher_coordinates(cg,cm))}
    for n,v in ((RAW,old_scales[RAW]),(TEACHER,old_scales[TEACHER]),(CONFIG,prior_scales[CONFIG])):
        require(np.isclose(scales[n],v,rtol=0,atol=1e-12),"direct_calibration_replay")
        # Use the exact archived scale after verification, preserving old rankings.
        scales[n]=float(v)
    specs={}
    grid={}
    for prefix,base in (("unit",RAW),("configured",CONFIG)):
        for a in ALPHAS:
            name="direct_"+prefix+"_bp"+str(round(10000*a))
            specs[name]=(base,a,scales[base],scales[TEACHER])
            grid[name]={"base":base,"alpha":a,"replay_control":False}
    for a in (.25,.5,.75):
        name="direct_hybrid_a"+str(round(100*a))
        specs[name]=(a,scales[RAW],scales[TEACHER])
        grid[name]={"base":RAW,"alpha":a,"replay_control":True}
    return scales,specs,grid

def summarize(result,grid):
    rows={}
    for name,info in grid.items():
        base=info["base"]
        score=overlap(result,name,TEACHER)
        reference=overlap(result,base,TEACHER)
        rows[name]={**info,"teacher_overlap":score,"base_teacher_overlap":reference,
                    "teacher_gain":score-reference,
                    "base_retention":overlap(result,base,name),
                    "unit_retention":overlap(result,RAW,name),
                    "configured_retention":overlap(result,CONFIG,name),
                    "genre_overlap":overlap(result,"genre_centered_cosine",name),
                    "mood_overlap":overlap(result,"mood_centered_cosine",name)}
    return rows

def run(bliss,feature,identity,library,association,split,manifest,diagonal,blend,observation,nq_report):
    start=time.perf_counter()
    report_paths=(diagonal,blend,observation,nq_report)
    expected=(DIAG_SHA,BLEND_SHA,OBS_SHA,NQ_SHA)
    require(tuple(file_digest(p).hex() for p in report_paths)==expected,"archived_report_digest")
    d,b,o,nq=(read_json(p,4*1024**2) for p in report_paths)
    w=configured_weights(o)
    r,parts=load_manifest(split,manifest)
    require(d["schema"]=="wp3-flr04-diagonal-ranking-v1" and d["status"]=="PASS"
            and b["schema"]=="wp3-flr06-calibrated-blends-v1" and b["status"]=="PASS"
            and b["flr04_report_sha256"]==DIAG_SHA
            and b["flr07_provisional_shortlist"]["bliss_only"]==WINNER
            and nq["schema"]=="nq03a-configured-static-sensitivity-v1" and nq["status"]=="PASS"
            and nq["observation_sha256"]==OBS_SHA and nq["flr06_report_sha256"]==BLEND_SHA
            and nq["flr06_shared_replay_max_abs_error"]<=1e-10,"prior_report_binding")
    for p in (d,b,nq):
        require(p["split_report_sha256"]==file_digest(split).hex()
                and p["private_manifest_sha256"]==r["private_manifest_sha256"]
                and p["snapshot_digests"]==r["snapshot_digests"]
                and p["feature_columns"]==list(BLISS_COLUMNS)
                and p["test_feature_rows_read"]==0,"prior_split_binding")
    paths=[guarded_path(p) for p in (bliss,feature,identity,library)]
    require(not any(a.samefile(c) for i,a in enumerate(paths) for c in paths[i+1:]),"distinct_sources")
    before=[stamp(p) for p in paths]
    digests={k:file_digest(p).hex() for k,p in zip(("bliss","essentia","identity","library"),paths)}
    require(digests==r["snapshot_digests"],"source_digest")
    assoc=read_json(association,4*1024**2)
    require(assoc["schema"]=="bliss-essentia-label-association-v1" and assoc["status"]=="PASS"
            and assoc["snapshot_digests"]=={k:digests[k] for k in ("bliss","essentia")},"association_binding")
    pins={name:assoc["models"][name]["model_key"] for name,_,_ in HEADS}
    require(pins==b["model_pins"]==d["model_pins"]==nq["model_pins"],"model_binding")
    tr,ca,va=parts["train"],parts["calibration"],parts["validation"]
    print("Load train Bliss, calibration and validation Bliss/Essentia; no test features",flush=True)
    with closing(readonly(paths[0])) as db:
        train=bliss_matrix(db,tr)
        cal=bliss_matrix(db,ca)
        val=bliss_matrix(db,va)
    with closing(readonly(paths[1])) as db:
        require(pinned_models(db,pins,True)==assoc["models"],"model_binding")
        cg,cm=profiles(db,ca,pins)
        vg,vm=profiles(db,va,pins)
    mu,sd=fit_scaling(train)
    require(all(np.array_equal(mu,p["training_mean"]) and np.array_equal(sd,p["training_std"]) for p in (d,b)),
            "training_scaling_replay")
    diag={n:np.asarray(d["models"][n]["standardized_squared_coordinate_weights"],dtype=np.float64) for n in ARMS}
    t=np.asarray(b["blend_models"][WINNER]["standardized_transform"],dtype=np.float64)
    factors,static_scales,contributions=geometry(cal,sd,w,t)
    static_methods=METHODS+ARMS+tuple(factors)
    require(list(static_methods)==nq["methods"],"nq_method_order")
    for name in static_scales:
        require(np.isclose(static_scales[name],nq["calibration_scales"][name],rtol=0,atol=1e-12),"nq_scale_replay")
    for name,c in contributions.items():
        require(np.allclose(c["raw_coordinate_multipliers"],nq["group_contributions"][name]["raw_coordinate_multipliers"],
                            rtol=0,atol=1e-12),"nq_weight_replay")
    scales,specs,grid=build_direct_grid(cal,mu,sd,w,cg,cm,b["calibration_scales"],nq["calibration_scales"])
    methods=static_methods+tuple(specs)
    print("Exhaustive validation retrieval:",len(methods),"methods; all pairs",flush=True)
    result=evaluate(train,val,vg,vm,[g for _,g in va],extra_weights=diag,
                    extra_transforms=factors,direct_blends=specs)
    require(result["common_geometry_valid"]==len(va),"validation_coverage")
    err_nq=compare_prior(result,nq)
    err_flr,counts=replay_shared(result,b,methods)
    primary=summarize(result,grid)
    for p,st,digest in zip(paths,before,digests.values()):
        require(stamp(p)==st and file_digest(p).hex()==digest and stamp(p)==st,"source_changed")
    require(tuple(file_digest(p).hex() for p in report_paths)==expected
            and file_digest(manifest).hex()==r["private_manifest_sha256"]
            and file_digest(split).hex()==b["split_report_sha256"],"research_input_changed")
    return {"schema":VERSION,"status":"PASS","exploratory_post_flr07":True,
            "nq03a_report_sha256":NQ_SHA,"flr06_report_sha256":BLEND_SHA,
            "flr04_report_sha256":DIAG_SHA,"observation_sha256":OBS_SHA,
            "nq03a_replay_max_abs_error":err_nq,"flr06_shared_replay_max_abs_error":err_flr,
            "flr06_shared_pair_counts":counts,"split_report_sha256":b["split_report_sha256"],
            "private_manifest_sha256":r["private_manifest_sha256"],"snapshot_digests":digests,
            "model_pins":pins,"feature_columns":list(BLISS_COLUMNS),"calibration_tracks":len(ca),
            "calibration_scales":scales,"alphas":list(ALPHAS),"methods":list(methods),"top_k":list(KS),
            "primary_endpoints":primary,"static_reference_endpoints":nq["primary_endpoints"],
            "requires_essentia_at_inference":True,"teacher_in_metric":True,
            "adaptive_weights_simulated":False,"native_retrieval_executed":False,
            "test_feature_rows_read":0,"model_refitted":False,"production_metric_selected":False,
            "human_quality_evaluated":False,"source_bytes_unchanged":True,
            "numpy_version":np.__version__,"elapsed_seconds":round(time.perf_counter()-start,3),**result}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("bliss-db","feature-db","repeat-identity-db","lyrion-library-db","association-report",
                 "split-report","private-manifest","diagonal-report","blend-report","observation-report",
                 "nq-report","output"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--closed-snapshots-opt-in",action="store_true")
    p.add_argument("--research-only-opt-in",action="store_true")
    a=p.parse_args()
    if not(a.closed_snapshots_opt_in and a.research_only_opt_in):
        p.error("closed snapshots and research-only opt-in required")
    try:
        require(not a.output.exists() and not a.output.is_symlink(),"output_must_be_new")
        result=run(a.bliss_db,a.feature_db,a.repeat_identity_db,a.lyrion_library_db,a.association_report,
                   a.split_report,a.private_manifest,a.diagonal_report,a.blend_report,a.observation_report,a.nq_report)
        write_new(a.output,encoded(result))
        print("PASS: DH-01 exploratory aggregate; no production qualification",flush=True)
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError,np.linalg.LinAlgError) as e:
        code=str(e) if isinstance(e,ValueError) and str(e).replace("_","").isalnum() and len(str(e))<100 else type(e).__name__
        raise SystemExit("DH-01 refused ("+code+")") from None
if __name__=="__main__":
    main()
