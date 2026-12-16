#!/usr/bin/env python3
"""FLR-04: positive diagonal metric learning from cross-component teacher triplets."""
import argparse
from contextlib import closing
import math
from pathlib import Path
import sqlite3
import time
import numpy as np

from benchmark_independent_engines import require, read_json, file_digest, readonly, BLISS_COLUMNS
from bliss_essentia_label_association import guarded_path, stamp, pinned_models, HEADS, head_row
from prepare_full_library_split import write_new, encoded
from evaluate_full_library_baselines import (load_manifest, bliss_matrix, center_unit, top_order,
    fit_scaling, evaluate, METHODS, KS, VERSION as BASELINE_VERSION)

VERSION = "wp3-flr04-diagonal-ranking-v1"
SEED = 20261216
FLOOR = .005
REG = .1
POS = 20
EXCLUDE = 100
BASELINE_SHA = "6cd3ccd7b1efd74d72ce075c54d5f1b74c3a073e0db3b1e2be5a6f4abed72142"
ARMS = ("diagonal_track_weighted","diagonal_group_weighted")

def sample_anchors(groups, valid):
    # Fixed stratified sample: each eligible group represented, with bounded
    # square-root allocation; restore target group weights in the objective.
    groups=np.asarray(groups)
    rng=np.random.default_rng(SEED)
    ids=[]
    for group in np.unique(groups):
        pool=np.flatnonzero((groups==group)&valid)
        require(len(pool)>0,"training_group_without_valid_teacher")
        count=min(len(pool),512,max(8,math.ceil(2*math.sqrt(len(pool)))))
        ids.extend(rng.choice(pool,size=count,replace=False).tolist())
    return np.asarray(sorted(ids),dtype=np.int64)

def build_triplets(z, genre, mood, groups, progress=False, pair_blocks=None):
    g,vg=center_unit(genre)
    m,vm=center_unit(mood)
    common=vg&vm
    groups=np.asarray(groups)
    anchors=sample_anchors(groups,common)
    rng=np.random.default_rng(SEED+1)
    norms=(z*z).sum(axis=1)
    blocks=[]
    for start in range(0,len(anchors),64):
        batch=anchors[start:start+64]
        gc=(1-np.clip(g[batch]@g.T,-1,1))/2
        mc=(1-np.clip(m[batch]@m.T,-1,1))/2
        teacher=(gc+mc)/2
        base=np.maximum(0,norms[batch,None]+norms[None,:]-2*z[batch]@z.T)
        for j,i in enumerate(batch):
            allowed=common & (groups!=groups[i])
            require(allowed.sum()>=EXCLUDE+2*POS,"insufficient_training_candidates")
            top=top_order(teacher[j],allowed,EXCLUDE)
            positives=top[:POS]
            negmask=allowed.copy()
            negmask[top]=False
            # Explicitly avoid false triplets across equal teacher distances.
            negmask &= teacher[j]>teacher[j,positives[-1]]
            hard=top_order(base[j],negmask,POS)
            negmask[hard]=False
            pool=np.flatnonzero(negmask)
            require(len(pool)>=POS,"insufficient_random_negatives")
            random=rng.choice(pool,size=POS,replace=False)
            if pair_blocks is not None:
                delta=z[positives]-z[i]
                pair_blocks.append((np.concatenate((delta,delta),axis=0),
                                    np.concatenate((z[hard]-z[i],z[random]-z[i]),axis=0)))
            dp=(z[positives]-z[i])**2
            blocks.append(np.concatenate(((z[hard]-z[i])**2-dp,
                                          (z[random]-z[i])**2-dp),axis=0))
        if progress and (start%512==0 or start+64>=len(anchors)):
            print("Train anchor mining:",min(start+64,len(anchors)),"/",len(anchors),flush=True)
    differences=np.concatenate(blocks,axis=0)
    require(np.isfinite(differences).all(),"invalid_triplet_features")
    _,inv,eligible_counts=np.unique(groups[common],return_inverse=True,return_counts=True)
    # Map each sampled anchor to its original eligible group size.
    labels=np.unique(groups[common])
    pop=dict(zip(labels.tolist(),eligible_counts.tolist()))
    sample_labels,sample_counts=np.unique(groups[anchors],return_counts=True)
    sample=dict(zip(sample_labels.tolist(),sample_counts.tolist()))
    weights=[]
    for mode in ARMS:
        aw=np.array([(pop[int(groups[i])] if mode==ARMS[0] else 1)/sample[int(groups[i])]
                     for i in anchors],dtype=np.float64)
        w=np.repeat(aw,2*POS)
        weights.append(w/w.sum())
    summary={"training_tracks":len(z),"common_teacher_tracks":int(common.sum()),
             "training_groups":len(labels),"sampled_anchors":len(anchors),
             "triplets":len(differences),"positives_per_anchor":POS,
             "hard_negatives_per_anchor":POS,"random_negatives_per_anchor":POS,
             "excluded_teacher_prefix":EXCLUDE,
             "largest_group_anchor_count":int(sample[labels[np.argmax(eligible_counts)]]),
             "largest_group_eligible_tracks":int(eligible_counts.max()),
             "track_weighted_largest_group_mass":float(eligible_counts.max()/common.sum()),
             "group_weighted_largest_group_mass":1/len(labels)}
    return differences,weights,summary

def project(v,floor=FLOOR):
    # Euclidean projection onto sum(w)=1 and w_i>=floor.
    n=len(v)
    budget=1-n*floor
    require(budget>0 and np.isfinite(v).all(),"invalid_projection")
    z=v-floor
    u=np.sort(z)[::-1]
    threshold=(np.cumsum(u)-budget)/np.arange(1,n+1)
    idx=np.flatnonzero(u>threshold)[-1]
    return np.maximum(z-threshold[idx],0)+floor

def objective(x,weights,w):
    n=len(w)
    margin=x@w
    regularizer=w-1/n
    loss=float(weights@np.logaddexp(0,-margin)+REG*n/2*(regularizer@regularizer))
    grad=-(x.T@(weights*np.exp(-np.logaddexp(0,margin))))+REG*n*regularizer
    return loss,grad

def hessian(x,weights,w):
    margin=x@w
    curvature=weights*np.exp(-np.logaddexp(0,margin)-np.logaddexp(0,-margin))
    h=x.T@(x*curvature[:,None])
    return (h+h.T)*.5+REG*len(w)*np.eye(len(w))

def feasible(y):
    y=np.maximum(y,FLOOR)
    y[np.argmax(y)]+=1.-y.sum()
    require((y>=FLOOR-1e-13).all() and abs(y.sum()-1)<1e-12,"qp_feasibility")
    return y

def quadratic_step(w,grad,h):
    """Solve the strictly convex Newton model on the lower-bounded simplex."""
    y=w.copy()
    active=y<=FLOOR+1e-14
    y[active]=FLOOR
    y=feasible(y)
    n=len(w)
    for _ in range(8*n*n):
        free=np.flatnonzero(~active)
        qgrad=grad+h@(y-w)
        hf=h[np.ix_(free,free)]
        uv=np.linalg.solve(hf,np.column_stack((-qgrad[free],np.ones(len(free)))))
        direction=uv[:,0]-uv[:,1]*(uv[:,0].sum()/uv[:,1].sum())
        direction[np.argmax(y[free])]-=direction.sum()
        p=np.zeros(n)
        p[free]=direction
        crossing=free[y[free]+direction<FLOOR-1e-13]
        if len(crossing):
            ratios=(y[crossing]-FLOOR)/(-p[crossing])
            k=int(np.argmin(ratios))
            block=crossing[k]
            y+=max(0.,min(1.,float(ratios[k])))*p
            y[block]=FLOOR
            active[block]=True
            y=feasible(y)
            continue
        y=feasible(y+p)
        qgrad=grad+h@(y-w)
        level=float(qgrad[free].mean())
        locked=np.flatnonzero(active)
        if not len(locked):
            return y-w
        worst=locked[np.argmin(qgrad[locked])]
        if qgrad[worst]>=level-1e-10:
            return y-w
        active[worst]=False
    raise ValueError("newton_qp_not_converged")

def fit(x,weights):
    require(x.ndim==2 and len(x)==len(weights) and len(x)>0 and np.isfinite(x).all()
            and np.isfinite(weights).all() and (weights>0).all()
            and abs(weights.sum()-1)<1e-10,"invalid_training")
    w=np.full(x.shape[1],1/x.shape[1])
    initial,_=objective(x,weights,w)
    fallback=0
    it=0
    while True:
        value,grad=objective(x,weights,w)
        residual=float(np.max(np.abs(project(w-grad)-w)))
        if residual<=1e-8:
            break
        if it>=100:
            print("Convergence failure: iterations=",it,"objective=",value,
                  "residual=",residual,flush=True)
            raise ValueError("optimizer_not_converged")
        h=hessian(x,weights,w)
        try:
            direction=quadratic_step(w,grad,h)
        except (ValueError,np.linalg.LinAlgError):
            direction=project(w-grad)-w
            fallback+=1
        if grad@direction>=0:
            direction=project(w-grad)-w
            fallback+=1
        step=1.
        accepted=False
        allowance=16*np.finfo(float).eps*max(1.,abs(value))
        for _ in range(60):
            candidate=feasible(w+step*direction)
            delta=candidate-w
            loss,cgrad=objective(x,weights,candidate)
            cres=float(np.max(np.abs(project(candidate-cgrad)-candidate)))
            # Near the optimum, objective improvement can be below one ulp.
            # Do not accept unchanged loss without a reduced stationarity residual.
            if ((grad@delta<0 and loss<value and loss<=value+1e-4*(grad@delta)) or
                (loss<=value+allowance and cres<.5*residual)):
                w=candidate
                accepted=True
                break
            step*=.5
        if not accepted:
            print("Line search failure: iterations=",it,"objective=",value,
                  "residual=",residual,flush=True)
            raise ValueError("optimizer_line_search")
        it+=1
    require(np.isfinite(w).all() and (w>=FLOOR-1e-12).all() and abs(w.sum()-1)<1e-10
            and value<=initial+1e-12,"optimizer_result")
    margins=x@w
    # Convexity: f(w)-f* <= max_s grad·(w-s) on the feasible simplex.
    gap=max(0.,float(grad@(w-FLOOR)-(1-len(w)*FLOOR)*grad.min()))
    return w,{"solver":"active_set_damped_newton_v1",
              "initial_objective":initial,"final_objective":value,"iterations":it,
              "converged":True,"projected_gradient_inf_norm":residual,
              "convex_objective_gap_upper_bound":gap,
              "projected_gradient_fallback_steps":fallback,
              "training_pair_order_accuracy":float(weights@(margins>0)),
              "unit_standardized_order_accuracy":float(weights@((x.mean(axis=1))>0))}

def profiles(db,rows,pins):
    values=[[],[]]
    for key,_ in rows:
        heads=[head_row(db,key,name,cap,dim,pins[name])[0] for name,cap,dim in HEADS]
        require(all(h is not None for h in heads) and heads[0][1:]==heads[1][1:],"head_state")
        for target,head in zip(values,heads):
            target.append(head[0])
    return tuple(np.asarray(p,dtype=np.float64) for p in values)

def compare_prior(result,prior):
    for k in ("validation_tracks","genre_geometry_valid","mood_geometry_valid","common_geometry_valid"):
        require(result[k]==prior[k],"baseline_coverage_replay")
    maxdiff=0.
    for scope,a in prior["scopes"].items():
        b=result["scopes"][scope]
        for k in ("queries","requested_queries","query_groups","requested_groups"):
            require(a[k]==b[k],"baseline_query_replay")
        for pair,ks in a["overlap"].items():
            for k,metrics in ks.items():
                for name,val in metrics.items():
                    maxdiff=max(maxdiff,abs(val-b["overlap"][pair][k][name]))
        for method,ks in a["same_group_neighbor_fraction_query_macro"].items():
            for k,v in ks.items():
                maxdiff=max(maxdiff,abs(v-b["same_group_neighbor_fraction_query_macro"][method][k]))
    require(maxdiff<=1e-10,"baseline_score_replay")
    return maxdiff

def run(bliss,feature,identity,library,association,split,manifest,baseline):
    start=time.perf_counter()
    r,parts=load_manifest(split,manifest)
    require(file_digest(baseline).hex()==BASELINE_SHA,"flr03_original_digest")
    prior=read_json(baseline,4*1024**2)
    require(prior["schema"]==BASELINE_VERSION and prior["status"]=="PASS"
            and prior["split_report_sha256"]==file_digest(split).hex()
            and prior["private_manifest_sha256"]==r["private_manifest_sha256"]
            and prior["snapshot_digests"]==r["snapshot_digests"],"baseline_binding")
    paths=[guarded_path(p) for p in (bliss,feature,identity,library)]
    require(not any(a.samefile(b) for i,a in enumerate(paths) for b in paths[i+1:]),"distinct_sources")
    before=[stamp(p) for p in paths]
    digests={k:file_digest(p).hex() for k,p in zip(("bliss","essentia","identity","library"),paths)}
    require(digests==r["snapshot_digests"],"source_digest")
    assoc=read_json(association,4*1024**2)
    require(assoc["schema"]=="bliss-essentia-label-association-v1" and assoc["status"]=="PASS"
            and assoc["snapshot_digests"]=={k:digests[k] for k in ("bliss","essentia")},"association_binding")
    pins={name:assoc["models"][name]["model_key"] for name,_,_ in HEADS}
    require(pins==prior["model_pins"],"model_binding")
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
    x,weights,mining=build_triplets((train-mu)/sd,tg,tm,[g for _,g in tr],progress=True)
    models={}
    diagonals={}
    for name,weight in zip(ARMS,weights):
        print("Fit:",name,flush=True)
        w,fitinfo=fit(x,weight)
        print("Converged:",name,"iterations:",fitinfo["iterations"],
              "residual:",fitinfo["projected_gradient_inf_norm"],
              "gap bound:",fitinfo["convex_objective_gap_upper_bound"],flush=True)
        diagonals[name]=w
        models[name]={**fitinfo,"standardized_squared_coordinate_weights":w.tolist(),
                      "raw_coordinate_multipliers":(np.sqrt(w)/sd).tolist()}
    print("Exhaustive validation retrieval; no test evaluation",flush=True)
    results=evaluate(train,val,vg,vm,[g for _,g in va],extra_weights=diagonals)
    maxdiff=compare_prior(results,prior)
    for p,st,digest in zip(paths,before,digests.values()):
        require(stamp(p)==st and file_digest(p).hex()==digest and stamp(p)==st,"source_changed")
    require(file_digest(manifest).hex()==r["private_manifest_sha256"]
            and file_digest(split).hex()==prior["split_report_sha256"]
            and file_digest(baseline).hex()==BASELINE_SHA,"research_input_changed")
    return {"schema":VERSION,"status":"PASS","flr03_report_sha256":BASELINE_SHA,
            "flr03_baseline_replay_max_abs_error":maxdiff,
            "split_report_sha256":prior["split_report_sha256"],
            "private_manifest_sha256":r["private_manifest_sha256"],"snapshot_digests":digests,
            "model_pins":pins,"seed":SEED,"weight_floor":FLOOR,"regularization":REG,
            "feature_columns":list(BLISS_COLUMNS),"training_mean":mu.tolist(),"training_std":sd.tolist(),
            "mining":mining,"models":models,"methods":list(METHODS+ARMS),"top_k":list(KS),
            "calibration_feature_rows_read":0,"test_feature_rows_read":0,"source_bytes_unchanged":True,
            "teacher_model_fitted":False,"bliss_diagonal_fitted":True,"production_metric_selected":False,
            "human_quality_evaluated":False,"numpy_version":np.__version__,
            "elapsed_seconds":round(time.perf_counter()-start,3),**results}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("bliss-db","feature-db","repeat-identity-db","lyrion-library-db","association-report",
                 "split-report","private-manifest","baseline-report","output"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--closed-snapshots-opt-in",action="store_true")
    p.add_argument("--research-only-opt-in",action="store_true")
    a=p.parse_args()
    if not(a.closed_snapshots_opt_in and a.research_only_opt_in):
        p.error("closed snapshots and research-only opt-in required")
    try:
        require(not a.output.exists() and not a.output.is_symlink(),"output_must_be_new")
        r=run(a.bliss_db,a.feature_db,a.repeat_identity_db,a.lyrion_library_db,
              a.association_report,a.split_report,a.private_manifest,a.baseline_report)
        write_new(a.output,encoded(r))
        print("PASS: FLR-04 aggregate report only",flush=True)
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError) as e:
        # require() messages are fixed diagnostic codes, not private keys.
        code=str(e) if isinstance(e,ValueError) and str(e).replace("_","").isalnum() and len(str(e))<100 else type(e).__name__
        raise SystemExit("FLR-04 refused ("+code+")") from None

if __name__=="__main__":
    main()
