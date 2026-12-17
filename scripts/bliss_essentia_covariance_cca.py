#!/usr/bin/env python3
"""WP3: descriptive covariance, tempo and regularized CCA on the same cohort.

Uses NumPy only in this offline research program. No training/evaluation
split, inference, metric publication, audio or per-track output.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sqlite3
import struct
import time

import numpy as np

from bliss_essentia_label_association import association, HEADS, BLISS_COLUMNS
from benchmark_independent_engines import require

RIDGES = (0.01, 0.1, 1.0)
REPLAY_TOL = 1e-10
MAX_REFERENCE_BYTES = 2*1024*1024


def quantiles(x):
    return {str(p):float(v) for p,v in zip(
        (0,1,5,25,50,75,95,99,100),
        np.percentile(x,(0,1,5,25,50,75,95,99,100),method="linear"))}


def matrix_list(a, valid=None):
    if valid is None:
        return a.tolist()
    return [[float(v) if valid[i] and valid[j] else None
             for j,v in enumerate(row)] for i,row in enumerate(a)]


def inv_sqrt(a, ridge):
    eig,v=np.linalg.eigh((a+a.T)/2)
    require(float(eig.min()) >= -1e-9, "non_psd_correlation")
    return (v*(np.maximum(eig,0)+ridge)**(-0.5))@v.T


def cca(rxx, ryy, rxy, x_names, y_names, ridge):
    # Standardized variables, ridge in correlation units, never on a test
    # partition. Singular values of regularized whitened cross covariance
    # differ from ordinary Pearson of the resulting canonical variates.
    wx=inv_sqrt(rxx,ridge)
    wy=inv_sqrt(ryy,ridge)
    u,s,vt=np.linalg.svd(wx@rxy@wy,full_matrices=False)
    require(float(s.max()) <= 1+1e-9, "cca_value_out_of_bounds")
    a=wx@u
    b=wy@vt.T
    xv=np.diag(a.T@rxx@a)
    yv=np.diag(b.T@ryy@b)
    cross=np.diag(a.T@rxy@b)
    valid=(xv>1e-14)&(yv>1e-14)
    rho=[float(np.clip(cross[i]/math.sqrt(xv[i]*yv[i]),-1,1))
         if valid[i] else None for i in range(len(s))]
    # Structure loadings, correlations of original standardized variables
    # with canonical variates. Sign convention fixes largest X loading
    # positive; axes with near-equal singular values can rotate.
    comps=[]
    for i in range(min(5,len(s))):
        if not valid[i]:
            continue
        xl=(rxx@a[:,i])/math.sqrt(xv[i])
        yl=(ryy@b[:,i])/math.sqrt(yv[i])
        sign=1 if xl[np.argmax(np.abs(xl))]>=0 else -1
        def top(names, values):
            order=sorted(range(len(names)),key=lambda j:(-abs(values[j]),j))[:8]
            return [{"label":names[j],"loading":float(np.clip(sign*values[j],-1,1))}
                    for j in order]
        comps.append({"component":i+1,"bliss_structure_loadings":top(x_names,xl),
                      "essentia_structure_loadings":top(y_names,yl)})
    return {"ridge":ridge,"regularized_singular_values":np.clip(s,0,1).tolist(),
            "in_sample_canonical_variate_pearson":rho,"first_five_structure_loadings":comps}


def diagnostics(cols, models):
    # Copy before association standardizes its own columns in place.
    values=np.array(cols,dtype=np.float64,copy=True)
    require(values.ndim==2 and values.shape[0]==166 and values.shape[1]>=2
            and np.isfinite(values).all(),"invalid_matched_matrix")
    n=values.shape[1]
    tempo=values[0].copy()
    unique,counts=np.unique(tempo,return_counts=True)
    order=sorted(range(len(unique)),key=lambda i:(-counts[i],unique[i]))[:10]
    # Preserve the stored f32 Tempo coordinate. No assumption of BPM units.
    tp={"stored_coordinate_quantiles":quantiles(tempo),"distinct_values":len(unique),
        "zero_count":int(np.count_nonzero(tempo==0)),
        "negative_count":int(np.count_nonzero(tempo<0)),
        "most_common_values":[{"value":float(unique[i]),"count":int(counts[i])}
                              for i in order if counts[i]>=10]}
    mean=values.mean(axis=1)
    valid=np.ptp(values,axis=1)>0
    values-=mean[:,None]
    values[~valid]=0
    cov=(values@values.T)/(n-1)
    sd=np.sqrt(np.maximum(np.diag(cov),0))
    require(np.all(sd[valid]>0),"invalid_variance")
    denom=np.where(valid,sd,1)
    corr=cov/denom[:,None]/denom[None,:]
    corr=np.clip((corr+corr.T)/2,-1,1)
    # Force exact diagonal on active variables to stabilize eigen analysis.
    np.fill_diagonal(corr,valid.astype(float))
    names=list(BLISS_COLUMNS)+models["genre"]["labels"]+models["moodtheme"]["labels"]
    blocks={"bliss":(0,23),"genre":(23,110),"moodtheme":(110,166),
            "essentia_combined":(23,166)}
    internal={}
    for name,(lo,hi) in blocks.items():
        active=valid[lo:hi]
        c=corr[lo:hi,lo:hi]
        sub=c[np.ix_(active,active)]
        eig=np.maximum(np.linalg.eigvalsh(sub),0)[::-1] if sub.size else np.array([])
        total=float(eig.sum())
        block_names=names[lo:hi] if name!="essentia_combined" else [
            "genre:"+x for x in models["genre"]["labels"]]+[
            "moodtheme:"+x for x in models["moodtheme"]["labels"]]
        internal[name]={"labels":block_names,"constant_labels":
                        [label for label,ok in zip(block_names,active) if not ok],
                        "means":mean[lo:hi].tolist(),"sample_sd":sd[lo:hi].tolist(),
                        "sample_covariance":cov[lo:hi,lo:hi].tolist(),
                        "pearson":matrix_list(c,active),
                        "correlation_eigenvalues":eig.tolist(),
                        "first_pc_variance_fraction":float(eig[0]/total) if total else None,
                        "participation_ratio":float(total**2/(eig@eig)) if total else None}
    x=np.flatnonzero(valid[:23])
    results={}
    for name,(lo,hi) in list(blocks.items())[1:]:
        y=np.flatnonzero(valid[lo:hi])+lo
        results[name]=[cca(corr[np.ix_(x,x)],corr[np.ix_(y,y)],
                           corr[np.ix_(x,y)],[names[i] for i in x],
                           [internal[name]["labels"][i-lo] for i in y],ridge)
                       for ridge in RIDGES] if len(x) and len(y) else []
    # Marginal cross correlations from the independent vectorized covariance
    # calculation, used for numerical parity with the existing stdlib method.
    cross={}
    for name,(lo,hi) in list(blocks.items())[1:3]:
        cross[name]=[[float(corr[i,j]) if valid[i] and valid[j] else None
                      for j in range(lo,hi)] for i in range(23)]
    return {"tempo":tp,"internal":internal,"cca":results,"cross_recomputed":cross}


def verify_matrices(a,b):
    require(set(a)==set(b),"replay_head_mismatch")
    error=0.0
    for name in a:
        x,y=np.asarray(a[name],dtype=float),np.asarray(b[name],dtype=float)
        require(x.shape==y.shape and np.array_equal(np.isnan(x),np.isnan(y)),
                "replay_shape_or_missingness_mismatch")
        mask=~np.isnan(x)
        require(np.isfinite(x[mask]).all() and np.isfinite(y[mask]).all(),
                "invalid_replay_value")
        if mask.any():
            error=max(error,float(np.max(np.abs(x[mask]-y[mask]))))
    require(error<=REPLAY_TOL,"correlation_replay_mismatch")
    return error


def run(bliss, feature, pins, preview, reference):
    started=time.perf_counter()
    with Path(reference).open("rb") as f:
        raw=f.read(MAX_REFERENCE_BYTES+1)
    require(len(raw)<=MAX_REFERENCE_BYTES,"reference_report_too_large")
    old=json.loads(raw)
    require(old.get("schema")=="bliss-essentia-label-association-v1"
            and old.get("status")=="PASS" and old.get("source_bytes_unchanged") is True,
            "prior_pass_report_required")
    report=association(bliss,feature,pins,preview,diagnostics=diagnostics)
    for k in ("snapshot_digests","matched_track_count","bliss_columns","models",
              "bliss_catalog","matched_coverage","head_coverage"):
        require(old[k]==report[k],"prior_cohort_or_snapshot_mismatch")
    current=report["pearson_rows_bliss_columns_essentia_labels"]
    old_error=verify_matrices(old["pearson_rows_bliss_columns_essentia_labels"],current)
    extra=report.pop("diagnostics")
    independent_error=verify_matrices(current,extra.pop("cross_recomputed"))
    report.pop("pearson_rows_bliss_columns_essentia_labels")
    report.update(extra)
    report.update(schema="bliss-essentia-covariance-cca-v1",
                  reference_report_sha256=hashlib.sha256(raw).hexdigest(),
                  prior_matrix_max_abs_error=old_error,
                  independent_matrix_max_abs_error=independent_error,
                  replay_tolerance=REPLAY_TOL,
                  cca_ridges=list(RIDGES),cca_fitted_in_sample=True,
                  cca_holdout_evaluated=False,cca_weights_exported=False,
                  model_fitted=True,production_metric_selected=False,
                  numpy_version=np.__version__,
                  elapsed_seconds=round(time.perf_counter()-started,3))
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("bliss-db","feature-db","reference-report","output"):
        p.add_argument("--"+name,type=Path,required=True)
    for name,_,_ in HEADS:
        p.add_argument("--"+name+"-model-key",required=True)
    for flag in ("closed-snapshots-opt-in","experimental-preview-opt-in","research-only-opt-in"):
        p.add_argument("--"+flag,action="store_true")
    a=p.parse_args()
    if not a.closed_snapshots_opt_in or not a.research_only_opt_in:
        p.error("explicit closed snapshot and research consent required")
    try:
        require(not a.output.exists() and not a.output.is_symlink(),"output_must_be_new")
        result=run(a.bliss_db,a.feature_db,
                   {"genre":a.genre_model_key,"moodtheme":a.moodtheme_model_key},
                   a.experimental_preview_opt_in,a.reference_report)
        raw=(json.dumps(result,indent=2,allow_nan=False)+"\n").encode()
        fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as stream:
            stream.write(raw)
        print("PASS: prior cohort replay and descriptive regularized CCA")
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError,
            struct.error,np.linalg.LinAlgError) as exc:
        raise SystemExit("Covariance/CCA refused ("+type(exc).__name__+")") from None


if __name__=="__main__":
    main()
