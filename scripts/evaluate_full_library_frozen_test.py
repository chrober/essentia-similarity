#!/usr/bin/env python3
"""FLR-07: one frozen candidate and pure controls, one held-out test."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import time
import numpy as np
from benchmark_independent_engines import require, read_json, file_digest, readonly
from bliss_essentia_label_association import guarded_path, stamp
from prepare_full_library_split import write_new, encoded
from evaluate_full_library_baselines import load_manifest, bliss_matrix, fit_scaling, evaluate, METHODS, KS
from learn_full_library_diagonal import compare_prior, profiles, ARMS
from learn_full_library_scatter import DIAG_SHA
from evaluate_full_library_blends import run as replay_blends, shortlist, overlap, RAW, TEACHER, SCATTER_SHA

VERSION="wp3-flr07-frozen-test-v1"
BLEND_SHA="8732cb510447f88c54ba14c59913f03f683bcdf430f746915a947ddf067f55a5"
WINNER="blend_diagonal_track_weighted_a50"
CONTROLS=METHODS+ARMS+("mahalanobis_shrinkage","scatter_track_r2","scatter_track_r4",
    "scatter_track_r8","scatter_track_axis_r4","scatter_group_r2","scatter_group_r4",
    "scatter_group_r8","scatter_group_axis_r4")
FROZEN=CONTROLS+(WINNER,)

def frozen_models(d,s,b):
    require(b["schema"]=="wp3-flr06-calibrated-blends-v1" and b["status"]=="PASS"
            and b["test_feature_rows_read"]==0 and b["flr05_replay_max_abs_error"]<=1e-10
            and b["preservation_floor"]==.7 and b["alphas"]==[.25,.5,.75],
            "frozen_blend_report")
    rows,chosen=shortlist(b,b["blend_models"])
    require(rows==b["primary_endpoints"] and chosen==b["flr07_provisional_shortlist"]
            and chosen=={"bliss_only":WINNER,"direct_hybrid":None},"frozen_shortlist")
    require(tuple(s["methods"])==CONTROLS and tuple(b["methods"][:16])==CONTROLS,
            "frozen_controls")
    weights={n:np.asarray(d["models"][n]["standardized_squared_coordinate_weights"],dtype=np.float64) for n in ARMS}
    transforms={n:np.asarray(s["models"][n]["standardized_transform"],dtype=np.float64)
                for n in CONTROLS[len(METHODS)+len(ARMS):]}
    model=b["blend_models"][WINNER]
    require(model["family"]=="bliss_only" and model["component"]==ARMS[0]
            and model["alpha"]==.5 and model["teacher_transferred"],"frozen_winner")
    t=np.asarray(model["standardized_transform"],dtype=np.float64)
    sd=np.asarray(b["training_std"],dtype=np.float64)
    scales=b["calibration_scales"]
    expected=np.diag(.5*sd**2/scales[RAW]+.5*weights[ARMS[0]]/scales[ARMS[0]])
    require(t.shape==(23,23) and np.isfinite(t).all() and np.linalg.matrix_rank(t)==23
            and np.allclose(t@t.T,expected,rtol=0,atol=1e-12),"frozen_winner_geometry")
    transforms[WINNER]=t
    require(METHODS+tuple(weights)+tuple(transforms)==FROZEN,"frozen_method_order")
    return weights,transforms

def endpoint(result):
    base=overlap(result,RAW,TEACHER)
    score=overlap(result,WINNER,TEACHER)
    retain=overlap(result,RAW,WINNER)
    return {"baseline_teacher_overlap":base,"winner_teacher_overlap":score,
            "teacher_gain":score-base,"bliss_retention":retain,
            "preservation_floor":.7,"both_criteria_met":retain>=.7 and score>base}

def run(bliss,feature,identity,library,association,split,manifest,diagonal,scatter,blend):
    start=time.perf_counter()
    report_paths=(diagonal,scatter,blend)
    expected=(DIAG_SHA,SCATTER_SHA,BLEND_SHA)
    require(tuple(file_digest(p).hex() for p in report_paths)==expected,"frozen_report_digest")
    d,s,b=(read_json(p,4*1024**2) for p in report_paths)
    r,parts=load_manifest(split,manifest)
    require(b["split_report_sha256"]==file_digest(split).hex()
            and b["private_manifest_sha256"]==r["private_manifest_sha256"]
            and b["snapshot_digests"]==r["snapshot_digests"],"frozen_split_binding")
    weights,transforms=frozen_models(d,s,b)
    # Verify the original validation experiment and calibration before test access.
    print("Replay FLR-06 validation and calibration before test access",flush=True)
    replay=replay_blends(bliss,feature,identity,library,association,split,manifest,diagonal,scatter)
    err=compare_prior(replay,b)
    require(replay["flr07_provisional_shortlist"]==b["flr07_provisional_shortlist"]
            and replay["methods"]==b["methods"],"validation_shortlist_replay")
    for n,v in b["calibration_scales"].items():
        require(np.isclose(replay["calibration_scales"][n],v,rtol=1e-12,atol=1e-12),"calibration_scale_replay")
    for n,v in b["blend_models"].items():
        if "standardized_transform" in v:
            require(np.allclose(replay["blend_models"][n]["standardized_transform"],v["standardized_transform"],
                                rtol=0,atol=1e-12),"blend_transform_replay")
    paths=[guarded_path(p) for p in (bliss,feature,identity,library)]
    require(not any(a.samefile(c) for i,a in enumerate(paths) for c in paths[i+1:]),"distinct_sources")
    before=[stamp(p) for p in paths]
    digests={k:file_digest(p).hex() for k,p in zip(("bliss","essentia","identity","library"),paths)}
    require(digests==r["snapshot_digests"],"source_digest")
    tr,te=parts["train"],parts["test"]
    require(len(te)==9754,"frozen_test_count")
    print("Frozen test evaluation: 17 methods; no selection or fitting",flush=True)
    with closing(readonly(paths[0])) as db:
        train=bliss_matrix(db,tr)
        x=bliss_matrix(db,te)
    mu,sd=fit_scaling(train)
    require(np.array_equal(mu,b["training_mean"]) and np.array_equal(sd,b["training_std"]),"training_scaling_replay")
    with closing(readonly(paths[1])) as db:
        g,m=profiles(db,te,b["model_pins"])
    result=evaluate(train,x,g,m,[group for _,group in te],extra_weights=weights,extra_transforms=transforms)
    require(result["common_geometry_valid"]==len(te),"test_coverage")
    for scope in result["scopes"].values():
        require(scope["queries"]==len(te) and scope["query_groups"]==len({group for _,group in te}),"test_query_coverage")
    for path,st,digest in zip(paths,before,digests.values()):
        require(stamp(path)==st and file_digest(path).hex()==digest and stamp(path)==st,"source_changed")
    require(tuple(file_digest(p).hex() for p in report_paths)==expected
            and file_digest(split).hex()==b["split_report_sha256"]
            and file_digest(manifest).hex()==r["private_manifest_sha256"],"research_input_changed")
    # Shared retrieval helper names its input validation_tracks; this call is test only.
    require(result.pop("validation_tracks")==len(te),"test_count")
    return {"schema":VERSION,"status":"PASS","flr06_report_sha256":BLEND_SHA,
            "flr06_validation_replay_max_abs_error":err,"split_report_sha256":b["split_report_sha256"],
            "private_manifest_sha256":r["private_manifest_sha256"],"snapshot_digests":digests,"model_pins":b["model_pins"],
            "methods":list(FROZEN),"top_k":list(KS),"selected_candidate":WINNER,"direct_hybrid_selected":None,
            "validation_primary_endpoint":endpoint(b),"test_primary_endpoint":endpoint(result),
            "test_tracks":len(te),"test_groups":len({group for _,group in te}),"test_feature_rows_read":len(te),
            "source_bytes_unchanged":True,"test_used_for_selection":False,"model_refitted":False,
            "production_metric_selected":False,"human_quality_evaluated":False,"external_independent_test":False,
            "numpy_version":np.__version__,"elapsed_seconds":round(time.perf_counter()-start,3),**result}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("bliss-db","feature-db","repeat-identity-db","lyrion-library-db","association-report",
                 "split-report","private-manifest","diagonal-report","scatter-report","blend-report","output"):
        p.add_argument("--"+name,type=Path,required=True)
    for name in ("closed-snapshots-opt-in","research-only-opt-in","frozen-test-opt-in"):
        p.add_argument("--"+name,action="store_true")
    a=p.parse_args()
    if not(a.closed_snapshots_opt_in and a.research_only_opt_in and a.frozen_test_opt_in):
        p.error("closed snapshots, research-only and frozen test opt-ins required")
    try:
        require(not a.output.exists() and not a.output.is_symlink(),"output_must_be_new")
        result=run(a.bliss_db,a.feature_db,a.repeat_identity_db,a.lyrion_library_db,a.association_report,
                   a.split_report,a.private_manifest,a.diagonal_report,a.scatter_report,a.blend_report)
        write_new(a.output,encoded(result))
        print("PASS: frozen test aggregate; not a production qualification",flush=True)
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError,np.linalg.LinAlgError) as e:
        code=str(e) if isinstance(e,ValueError) and str(e).replace("_","").isalnum() and len(str(e))<100 else type(e).__name__
        raise SystemExit("FLR-07 refused ("+code+")") from None
if __name__=="__main__":
    main()
