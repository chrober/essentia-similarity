#!/usr/bin/env python3
"""FLR-06: calibration-only distance scales, frozen validation blend grid."""
import argparse
from contextlib import closing
import itertools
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
from full_library_blend_geometry import (ALPHAS, PRESERVATION_FLOOR, SCATTER_ARMS, AXIS_ARMS,
    mean_pair_squared_distance, learned_blend_transform, teacher_coordinates, select_pure_arm)

VERSION="wp3-flr06-calibrated-blends-v1"
SCATTER_SHA="f5711397092c70b424c0ee045459170f90b73c7de883d596fe2931dfdca271aa"
RAW="bliss_static_unit"
TEACHER="equal_head_cost"

def overlap(result,a,b):
    o=result["scopes"]["other_identity_groups"]["overlap"]
    key=a+"__"+b if a+"__"+b in o else b+"__"+a
    v=float(o[key]["20"]["group_macro"])
    require(np.isfinite(v) and 0<=v<=1,"invalid_overlap")
    return v

def shortlist(result,grid):
    base=overlap(result,RAW,TEACHER)
    rows={}
    for name,info in grid.items():
        score=overlap(result,name,TEACHER)
        retain=overlap(result,RAW,name)
        rows[name]={"teacher_overlap":score,"bliss_retention":retain,
                    "teacher_gain":score-base,
                    "eligible":retain>=PRESERVATION_FLOOR and score>base}
    selected={}
    for family in ("bliss_only","direct_hybrid"):
        eligible=[n for n in grid if grid[n]["family"]==family and rows[n]["eligible"]]
        selected[family]=min(eligible,key=lambda n:(-rows[n]["teacher_overlap"],grid[n]["alpha"],n)) if eligible else None
    return rows,selected

def make_grid(z,sd,cal_g,cal_m,diagonals,transforms,scatter_report):
    selected=[select_pure_arm(scatter_report,SCATTER_ARMS),select_pure_arm(scatter_report,AXIS_ARMS)]
    components={name:np.diag(np.sqrt(diagonals[name])) for name in ARMS}
    for name in ["mahalanobis_shrinkage",*selected]:
        components[name]=transforms[name]
    raw_scale=mean_pair_squared_distance(z*sd)
    teacher_scale=mean_pair_squared_distance(teacher_coordinates(cal_g,cal_m))
    scales={RAW:raw_scale,TEACHER:teacher_scale}
    grid={}
    factors={}
    direct={}
    for name,t in components.items():
        scales[name]=mean_pair_squared_distance(z@t)
        for a in ALPHAS:
            key="blend_"+name+"_a"+str(round(100*a))
            factors[key]=learned_blend_transform(sd,t,raw_scale,scales[name],a)
            grid[key]={"family":"bliss_only","component":name,"alpha":a,
                       "teacher_transferred":name!="mahalanobis_shrinkage",
                       "standardized_transform":factors[key].tolist()}
    for a in ALPHAS:
        key="direct_hybrid_a"+str(round(100*a))
        direct[key]=(a,raw_scale,teacher_scale)
        grid[key]={"family":"direct_hybrid","component":TEACHER,"alpha":a,
                   "teacher_transferred":False,"requires_teacher_at_inference":True}
    return selected,scales,grid,factors,direct

def run(bliss,feature,identity,library,association,split,manifest,diagonal,scatter):
    start=time.perf_counter()
    r,parts=load_manifest(split,manifest)
    require(file_digest(diagonal).hex()==DIAG_SHA and file_digest(scatter).hex()==SCATTER_SHA,
            "original_report_digest")
    d=read_json(diagonal,4*1024**2)
    s=read_json(scatter,4*1024**2)
    require(d["schema"]=="wp3-flr04-diagonal-ranking-v1" and d["status"]=="PASS"
            and s["schema"]=="wp3-flr05-local-scatter-v1" and s["status"]=="PASS"
            and s["flr04_report_sha256"]==DIAG_SHA and s["flr04_replay_max_abs_error"]<=1e-10,
            "prior_report_binding")
    for prior in (d,s):
        require(prior["split_report_sha256"]==file_digest(split).hex()
                and prior["private_manifest_sha256"]==r["private_manifest_sha256"]
                and prior["snapshot_digests"]==r["snapshot_digests"]
                and prior["test_feature_rows_read"]==0 and prior["calibration_feature_rows_read"]==0,
                "prior_split_binding")
    paths=[guarded_path(p) for p in (bliss,feature,identity,library)]
    require(not any(a.samefile(b) for i,a in enumerate(paths) for b in paths[i+1:]),"distinct_sources")
    before=[stamp(p) for p in paths]
    digests={k:file_digest(p).hex() for k,p in zip(("bliss","essentia","identity","library"),paths)}
    require(digests==r["snapshot_digests"],"source_digest")
    assoc=read_json(association,4*1024**2)
    require(assoc["schema"]=="bliss-essentia-label-association-v1" and assoc["status"]=="PASS"
            and assoc["snapshot_digests"]=={k:digests[k] for k in ("bliss","essentia")},"association_binding")
    pins={name:assoc["models"][name]["model_key"] for name,_,_ in HEADS}
    require(all(pins==p["model_pins"] and list(BLISS_COLUMNS)==p["feature_columns"] for p in (d,s)),
            "model_binding")
    tr,ca,va=parts["train"],parts["calibration"],parts["validation"]
    print("Load frozen training Bliss, calibration and validation rows",flush=True)
    with closing(readonly(paths[0])) as db:
        train=bliss_matrix(db,tr)
        cal=bliss_matrix(db,ca)
        val=bliss_matrix(db,va)
    with closing(readonly(paths[1])) as db:
        require(pinned_models(db,pins,True)==assoc["models"],"model_binding")
        cg,cm=profiles(db,ca,pins)
        vg,vm=profiles(db,va,pins)
    mu,sd=fit_scaling(train)
    require(all(np.array_equal(mu,p["training_mean"]) and np.array_equal(sd,p["training_std"])
                for p in (d,s)),"training_scaling_replay")
    diagonals={name:np.asarray(d["models"][name]["standardized_squared_coordinate_weights"],dtype=np.float64)
               for name in ARMS}
    transforms={}
    # Preserve the archived method order, not an arbitrary JSON key order.
    for name in s["methods"][len(METHODS)+len(ARMS):]:
        model=s["models"][name]
        t=np.asarray(model["standardized_transform"],dtype=np.float64)
        require(t.shape==(23,model["rank"]) and np.isfinite(t).all()
                and np.linalg.matrix_rank(t)==model["rank"]
                and np.allclose(t@t.T,model["standardized_psd_metric"],rtol=0,atol=1e-12)
                and abs(np.sum(t*t)-1)<1e-12,"archived_transform")
        transforms[name]=t
    old=METHODS+ARMS+tuple(transforms)
    require(list(old)==s["methods"],"method_order")
    selected,scales,grid,factors,direct=make_grid((cal-mu)/sd,sd,cg,cm,diagonals,transforms,s)
    print("Calibration scales:",len(scales),"selected scatter controls:",selected,flush=True)
    # Replay every old pair; compare new points to the five frozen references
    # and their own pure component. New-new overlaps are not endpoints.
    pairs=list(itertools.combinations(old,2))
    for name,info in grid.items():
        refs=set(METHODS)|{info["component"]}
        pairs.extend((ref,name) for ref in old if ref in refs)
    print("Exhaustive validation retrieval:",len(old)+len(grid),"methods;",len(pairs),"pairs",flush=True)
    result=evaluate(train,val,vg,vm,[g for _,g in va],extra_weights=diagonals,
                    extra_transforms={**transforms,**factors},direct_blends=direct,reference_pairs=pairs)
    require(result["common_geometry_valid"]==len(va),"validation_coverage")
    err=compare_prior(result,s)
    endpoints,selected_blends=shortlist(result,grid)
    for path,st,digest in zip(paths,before,digests.values()):
        require(stamp(path)==st and file_digest(path).hex()==digest and stamp(path)==st,"source_changed")
    require(file_digest(manifest).hex()==r["private_manifest_sha256"]
            and file_digest(split).hex()==s["split_report_sha256"]
            and file_digest(diagonal).hex()==DIAG_SHA and file_digest(scatter).hex()==SCATTER_SHA,
            "research_input_changed")
    return {"schema":VERSION,"status":"PASS","flr04_report_sha256":DIAG_SHA,
            "flr05_report_sha256":SCATTER_SHA,"flr05_replay_max_abs_error":err,
            "split_report_sha256":s["split_report_sha256"],"private_manifest_sha256":r["private_manifest_sha256"],
            "snapshot_digests":digests,"model_pins":pins,"feature_columns":list(BLISS_COLUMNS),
            "training_mean":mu.tolist(),"training_std":sd.tolist(),"training_tracks_for_standardization":len(tr),
            "calibration_tracks":len(ca),"calibration_groups":len({g for _,g in ca}),
            "calibration_pair_count":len(ca)*(len(ca)-1)//2,"calibration_scale_rule":"all_distinct_unordered_pair_mean",
            "calibration_scales":scales,"selected_scatter_components":selected,
            "alphas":list(ALPHAS),"preservation_floor":PRESERVATION_FLOOR,
            "blend_models":grid,"primary_endpoints":endpoints,"flr07_provisional_shortlist":selected_blends,
            "methods":list(old+tuple(grid)),"top_k":list(KS),"comparison_pairs":[list(p) for p in pairs],
            "test_feature_rows_read":0,"source_bytes_unchanged":True,"teacher_model_fitted":False,
            "production_metric_selected":False,"human_quality_evaluated":False,"numpy_version":np.__version__,
            "elapsed_seconds":round(time.perf_counter()-start,3),**result}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("bliss-db","feature-db","repeat-identity-db","lyrion-library-db","association-report",
                 "split-report","private-manifest","diagonal-report","scatter-report","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--closed-snapshots-opt-in",action="store_true")
    parser.add_argument("--research-only-opt-in",action="store_true")
    a=parser.parse_args()
    if not(a.closed_snapshots_opt_in and a.research_only_opt_in):
        parser.error("closed snapshots and research-only opt-in required")
    try:
        require(not a.output.exists() and not a.output.is_symlink(),"output_must_be_new")
        r=run(a.bliss_db,a.feature_db,a.repeat_identity_db,a.lyrion_library_db,
              a.association_report,a.split_report,a.private_manifest,a.diagonal_report,a.scatter_report)
        write_new(a.output,encoded(r))
        print("PASS: FLR-06 aggregate report only",flush=True)
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError,np.linalg.LinAlgError) as e:
        code=str(e) if isinstance(e,ValueError) and str(e).replace("_","").isalnum() and len(str(e))<100 else type(e).__name__
        raise SystemExit("FLR-06 refused ("+code+")") from None
if __name__=="__main__":
    main()
