#!/usr/bin/env python3
"""FLR-05: regularized local scatter and unsupervised Mahalanobis controls."""
import argparse
from contextlib import closing
import hashlib
from pathlib import Path
import sqlite3
import time
import numpy as np
from benchmark_independent_engines import require, read_json, file_digest, readonly, BLISS_COLUMNS
from bliss_essentia_label_association import guarded_path, stamp, pinned_models, HEADS
from prepare_full_library_split import write_new, encoded
from evaluate_full_library_baselines import load_manifest, bliss_matrix, fit_scaling, evaluate, METHODS, KS
from learn_full_library_diagonal import build_triplets, compare_prior, profiles, ARMS, VERSION as DIAG_VERSION

VERSION="wp3-flr05-local-scatter-v1"
DIAG_SHA="184ad29513f8cbd9deeb88ed26294f280a0fd3b9456ac3c5307326f7cc58a268"
SHRINK=.1
RANKS=(2,4,8)

def regularize(scatter):
    a=np.asarray(scatter,dtype=np.float64)
    require(a.ndim==2 and a.shape[0]==a.shape[1] and np.isfinite(a).all(),"invalid_scatter")
    a=(a+a.T)/2
    mean=float(np.trace(a)/len(a))
    require(mean>0,"zero_scatter")
    require(np.linalg.eigvalsh(a)[0]>=-1e-10*mean,"non_psd_scatter")
    return (1-SHRINK)*a+SHRINK*mean*np.eye(len(a))

def whitening(a):
    eig,v=np.linalg.eigh(a)
    require(np.isfinite(eig).all() and eig[0]>0,"nonpositive_scatter")
    return (v/np.sqrt(eig))@v.T

def normalize(t):
    norm=float(np.linalg.norm(t))
    require(np.isfinite(norm) and norm>0,"invalid_transform_norm")
    return t/norm

def covariance_control(z):
    # Training-only full-rank shrunk covariance inverse; no teacher.
    centered=z-z.mean(axis=0)
    cov=centered.T@centered/len(z)
    return normalize(whitening(regularize(cov)))

def pair_scatter(p,n,w):
    require(p.shape==n.shape and p.ndim==2 and len(w)==len(p)
            and np.isfinite(p).all() and np.isfinite(n).all()
            and np.isfinite(w).all() and (w>0).all()
            and abs(float(w.sum())-1)<1e-10,"invalid_pairs")
    return p.T@(p*w[:,None]),n.T@(n*w[:,None])

def scatter_models(positive,negative,ranks=RANKS):
    pp,nn=regularize(positive),regularize(negative)
    h=whitening(nn)
    a=h@pp@h
    eig,v=np.linalg.eigh((a+a.T)/2)
    require(np.isfinite(eig).all() and eig[0]>0,"invalid_generalized_eigenvalues")
    q=h@v
    err=float(np.max(np.abs(q.T@nn@q-np.eye(len(eig)))))
    require(err<1e-8,"generalized_whitening_residual")
    require(np.max(np.abs(pp@q-(nn@q)*eig))<1e-8*max(1.,np.linalg.norm(pp@q)),"generalized_eigen_residual")
    transforms={}
    details={}
    for rank in ranks:
        require(0<rank<len(eig),"invalid_low_rank")
        transforms["r"+str(rank)]=normalize(q[:,:rank])
        details["r"+str(rank)]={"rank":rank,"boundary_eigenvalue_gap":float(eig[rank]-eig[rank-1]),
                               "mean_generalized_ratio":float(eig[:rank].mean())}
    # Axis-restricted control of the same regularized trace objective at rank 4.
    rank=4
    if len(eig)>rank:
        ratios=np.diag(pp)/np.diag(nn)
        idx=np.argsort(ratios,kind="stable")[:rank]
        t=np.eye(len(eig))[:,idx]/np.sqrt(np.diag(nn)[idx])
        transforms["axis_r4"]=normalize(t)
        details["axis_r4"]={"rank":rank,"selected_feature_indices":idx.tolist(),
                            "mean_generalized_ratio":float(ratios[idx].mean())}
    return transforms,{"generalized_eigenvalues":eig.tolist(),"whitening_max_abs_residual":err,
                       "positive_scatter":positive.tolist(),"negative_scatter":negative.tolist(),
                       "variants":details}

def run(bliss,feature,identity,library,association,split,manifest,diagonal):
    start=time.perf_counter()
    r,parts=load_manifest(split,manifest)
    require(file_digest(diagonal).hex()==DIAG_SHA,"flr04_original_digest")
    prior=read_json(diagonal,4*1024**2)
    require(prior["schema"]==DIAG_VERSION and prior["status"]=="PASS"
            and prior["split_report_sha256"]==file_digest(split).hex()
            and prior["private_manifest_sha256"]==r["private_manifest_sha256"]
            and prior["snapshot_digests"]==r["snapshot_digests"],"diagonal_binding")
    paths=[guarded_path(p) for p in (bliss,feature,identity,library)]
    require(not any(a.samefile(b) for i,a in enumerate(paths) for b in paths[i+1:]),"distinct_sources")
    before=[stamp(p) for p in paths]
    digests={k:file_digest(p).hex() for k,p in zip(("bliss","essentia","identity","library"),paths)}
    require(digests==r["snapshot_digests"],"source_digest")
    assoc=read_json(association,4*1024**2)
    require(assoc["schema"]=="bliss-essentia-label-association-v1" and assoc["status"]=="PASS"
            and assoc["snapshot_digests"]=={k:digests[k] for k in ("bliss","essentia")},"association_binding")
    pins={name:assoc["models"][name]["model_key"] for name,_,_ in HEADS}
    require(pins==prior["model_pins"] and list(BLISS_COLUMNS)==prior["feature_columns"],"model_binding")
    tr,va=parts["train"],parts["validation"]
    print("Load frozen training and validation rows",flush=True)
    with closing(readonly(paths[0])) as db:
        train=bliss_matrix(db,tr)
        val=bliss_matrix(db,va)
    with closing(readonly(paths[1])) as db:
        require(pinned_models(db,pins,True)==assoc["models"],"model_binding")
        tg,tm=profiles(db,tr,pins)
        vg,vm=profiles(db,va,pins)
    mu,sd=fit_scaling(train)
    require(np.array_equal(mu,prior["training_mean"]) and np.array_equal(sd,prior["training_std"]),"training_scaling_replay")
    z=(train-mu)/sd
    pair_blocks=[]
    x,weights,mining=build_triplets(z,tg,tm,[g for _,g in tr],progress=True,pair_blocks=pair_blocks)
    require(mining==prior["mining"],"mining_summary_replay")
    p=np.concatenate([a for a,_ in pair_blocks],axis=0)
    n=np.concatenate([b for _,b in pair_blocks],axis=0)
    del pair_blocks
    require(np.array_equal(n*n-p*p,x),"triplet_difference_replay")
    # Recompute the old objective and pair order for both archived weights.
    from learn_full_library_diagonal import objective
    diagonals={}
    for name,w in zip(ARMS,weights):
        model=prior["models"][name]
        diag=np.asarray(model["standardized_squared_coordinate_weights"],dtype=np.float64)
        loss,_=objective(x,w,diag)
        require(abs(loss-model["final_objective"])<=1e-10,"diagonal_objective_replay")
        require(abs(float(w@((x@diag)>0))-model["training_pair_order_accuracy"])<=1e-10,"diagonal_accuracy_replay")
        diagonals[name]=diag
    fingerprint=hashlib.sha256()
    for matrix in (p,n):
        fingerprint.update(np.ascontiguousarray(matrix,dtype="<f8").tobytes())
    del x
    transforms={"mahalanobis_shrinkage":covariance_control(z)}
    scatter={}
    for name,w in zip(("track","group"),weights):
        pp,nn=pair_scatter(p,n,w)
        arms,info=scatter_models(pp,nn)
        scatter[name]=info
        for arm,t in arms.items():
            transforms["scatter_"+name+"_"+arm]=t
    del p,n
    print("Exhaustive validation retrieval:",len(METHODS)+len(diagonals)+len(transforms),"methods",flush=True)
    result=evaluate(train,val,vg,vm,[g for _,g in va],extra_weights=diagonals,extra_transforms=transforms)
    err=compare_prior(result,prior)
    for path,st,digest in zip(paths,before,digests.values()):
        require(stamp(path)==st and file_digest(path).hex()==digest and stamp(path)==st,"source_changed")
    require(file_digest(manifest).hex()==r["private_manifest_sha256"]
            and file_digest(split).hex()==prior["split_report_sha256"]
            and file_digest(diagonal).hex()==DIAG_SHA,"research_input_changed")
    models={name:{"rank":t.shape[1],"standardized_transform":t.tolist(),
                   "standardized_psd_metric":(t@t.T).tolist()} for name,t in transforms.items()}
    return {"schema":VERSION,"status":"PASS","flr04_report_sha256":DIAG_SHA,
            "flr04_replay_max_abs_error":err,"split_report_sha256":prior["split_report_sha256"],
            "private_manifest_sha256":r["private_manifest_sha256"],"snapshot_digests":digests,
            "model_pins":pins,"feature_columns":list(BLISS_COLUMNS),"training_mean":mu.tolist(),
            "training_std":sd.tolist(),"shrinkage":SHRINK,"ranks":list(RANKS),"mining":mining,
            "mined_pair_delta_sha256":fingerprint.hexdigest(),"scatter":scatter,"models":models,
            "methods":list(METHODS+ARMS+tuple(transforms)),"top_k":list(KS),
            "calibration_feature_rows_read":0,"test_feature_rows_read":0,"source_bytes_unchanged":True,
            "teacher_model_fitted":False,"production_metric_selected":False,"human_quality_evaluated":False,
            "numpy_version":np.__version__,"elapsed_seconds":round(time.perf_counter()-start,3),**result}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("bliss-db","feature-db","repeat-identity-db","lyrion-library-db","association-report",
                 "split-report","private-manifest","diagonal-report","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--closed-snapshots-opt-in",action="store_true")
    parser.add_argument("--research-only-opt-in",action="store_true")
    a=parser.parse_args()
    if not(a.closed_snapshots_opt_in and a.research_only_opt_in):
        parser.error("closed snapshots and research-only opt-in required")
    try:
        require(not a.output.exists() and not a.output.is_symlink(),"output_must_be_new")
        r=run(a.bliss_db,a.feature_db,a.repeat_identity_db,a.lyrion_library_db,
              a.association_report,a.split_report,a.private_manifest,a.diagonal_report)
        write_new(a.output,encoded(r))
        print("PASS: FLR-05 aggregate report only",flush=True)
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError,np.linalg.LinAlgError) as e:
        code=str(e) if isinstance(e,ValueError) and str(e).replace("_","").isalnum() and len(str(e))<100 else type(e).__name__
        raise SystemExit("FLR-05 refused ("+code+")") from None
if __name__=="__main__":
    main()
