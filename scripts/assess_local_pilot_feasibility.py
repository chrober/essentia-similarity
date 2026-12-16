#!/usr/bin/env python3
"""HQ-01C: aggregate-only feasibility of a prospective local blinded panel."""
import argparse
from collections import Counter
from contextlib import closing
from pathlib import Path
import sqlite3
import numpy as np
from benchmark_independent_engines import require, file_digest, readonly
from bliss_essentia_label_association import guarded_path, stamp, pinned_models
from evaluate_full_library_baselines import load_manifest, bliss_matrix, center_unit, top_order
from learn_full_library_diagonal import profiles
from evaluate_external_human_quality import frozen, read_bound, ARCHIVE, FLR_SHA, DH_SHA
from prepare_full_library_split import write_new, encoded

NQ_SHA="b855c832e4e587bfb4c4630481473468cb390a744341311f59f1453fa63b1586"
SPLIT_SHA="5691b532d14de7d390486379f26d17cca36ba498d3541e7c16c7b9a2728a9fb3"
CONTRASTS=(("U","H25"),("T","H50"),("C","CH"),("CT","CH"))
TRIALS=16
DEPTH=20
SEED=20261216

def rank_inputs(x,g,m,p,nq):
    gu,vg=center_unit(g)
    mu,vm=center_unit(m)
    require((vg&vm).all() and len(x)==len(g)==len(m),"common_coverage")
    data=nq["group_contributions"]
    cfg=np.asarray(data["configured_static_projection"]["raw_coordinate_multipliers"])
    ct=np.asarray(data["configured_plus_frozen_a10"]["raw_coordinate_multipliers"])
    require(cfg.shape==ct.shape==(23,) and np.isfinite(cfg).all() and np.isfinite(ct).all()
            and (cfg>0).all() and (ct>0).all(),"configured_multipliers")
    cs=nq["calibration_scales"]["configured_static_projection"]
    require(np.isfinite(cs) and cs>0,"configured_scale")
    return gu,mu,cfg,ct,cs

def rankings(x,g,m,groups,p,nq):
    gu,mu,cfg,ct,cs=rank_inputs(x,g,m,p,nq)
    def orders(i,methods,depth):
        delta=x-x[i]
        u=(delta*delta).sum(axis=1)/p["scales"][0]
        t=((delta*p["multipliers"])**2).sum(axis=1)
        e=(2-np.clip(gu@gu[i],-1,1)-np.clip(mu@mu[i],-1,1))/(4*p["scales"][1])
        e=np.maximum(0,e)
        c=((delta*cfg)**2).sum(axis=1)/cs
        ctf=((delta*ct)**2).sum(axis=1)
        costs={"U":u,"T":t,"H25":.975*u+.025*e,"H50":.95*u+.05*e,
               "C":c,"CT":ctf,"CH":.99*c+.01*e}
        allowed=groups!=groups[i]
        return tuple(top_order(costs[n],allowed,depth) for n in methods)
    return orders

def plan(groups,orders,trials=TRIALS,depth=DEPTH,seed=SEED):
    groups=np.asarray(groups)
    unique=np.unique(groups)
    count=trials*len(CONTRASTS)
    require(trials>0 and depth>0 and len(unique)>=count*3,"insufficient_group_capacity")
    rng=np.random.default_rng(seed)
    # Anchor groups and assignments frozen BEFORE examining any rank differences.
    anchor_groups=rng.permutation(unique)[:count]
    anchors=[int(rng.choice(np.flatnonzero(groups==g))) for g in anchor_groups]
    assigned=list(zip(anchors,np.repeat(np.arange(len(CONTRASTS)),trials)))
    order=rng.permutation(count)
    # Every anchor group reserved even if its trial is infeasible.
    reserved=set(int(g) for g in anchor_groups)
    used=set(reserved)
    selected=[]
    stats=[Counter() for _ in CONTRASTS]
    for j in order:
        i,k=assigned[int(j)]
        k=int(k)
        left,right=orders(i,CONTRASTS[k],depth)
        left,right=list(map(int,left)),list(map(int,right))
        require(len(left)==len(right)==depth and len(set(left))==len(set(right))==depth
                and all(0<=v<len(groups) and groups[v]!=groups[i] for v in left+right),"invalid_rankings")
        st=stats[k]
        st["shared_top_k_total"]+=len(set(left)&set(right))
        a=[v for v in left if v not in set(right)]
        b=[v for v in right if v not in set(left)]
        if not a or not b:
            st["identical_top_k"]+=1
            continue
        candidates=[(v,w) for v in a for w in b
                    if int(groups[v]) not in used and int(groups[w]) not in used and groups[v]!=groups[w]]
        if not candidates:
            st["no_group_disjoint_pair"]+=1
            continue
        v,w=candidates[int(rng.integers(len(candidates)))]
        used.update((int(groups[v]),int(groups[w])))
        selected.append((k,i,v,w))
        st["feasible"]+=1
    chosen=[int(groups[i]) for _,a,b,c in selected for i in (a,b,c)]
    require(len(chosen)==len(set(chosen)),"group_reuse")
    return selected,{"contrast_counts":[{"contrast":"/".join(c),"requested":trials,
                   "feasible":s["feasible"],"identical_top_k":s["identical_top_k"],
                   "no_group_disjoint_pair":s["no_group_disjoint_pair"],
                   "mean_shared_top_k_fraction":s["shared_top_k_total"]/(trials*depth)}
                  for c,s in zip(CONTRASTS,stats)],
            "unique_groups":len(unique),"reserved_anchor_groups":len(reserved),
            "selected_trials":len(selected),"selected_groups":len(chosen),
            "strict_group_disjoint":True,"greedy_assignment_not_maximal":True}

def run(bliss,essentia,manifest):
    panel=frozen()
    nq=read_bound(ARCHIVE/"nq-03a-static.json",NQ_SHA)
    dh=read_bound(ARCHIVE/"dh-01.json",DH_SHA)
    split=ARCHIVE/"flr-02.json"
    require(file_digest(split).hex()==SPLIT_SHA,"split_digest")
    r,parts=load_manifest(split,manifest)
    require(nq["status"]==dh["status"]=="PASS" and dh["nq03a_report_sha256"]==NQ_SHA
            and dh["private_manifest_sha256"]==r["private_manifest_sha256"]==nq["private_manifest_sha256"]
            and dh["snapshot_digests"]==r["snapshot_digests"]==nq["snapshot_digests"]
            and nq["model_pins"]==panel["pins"],"research_binding")
    paths=[guarded_path(p) for p in (bliss,essentia)]
    require(not paths[0].samefile(paths[1]),"distinct_snapshots")
    before=[stamp(p) for p in paths]
    sha={k:file_digest(p).hex() for k,p in zip(("bliss","essentia"),paths)}
    require(sha=={k:r["snapshot_digests"][k] for k in sha},"source_digest")
    va=parts["validation"]
    with closing(readonly(paths[0])) as db:
        x=bliss_matrix(db,va)
    with closing(readonly(paths[1])) as db:
        require(pinned_models(db,panel["pins"],True)==panel["models"],"model_binding")
        g,m=profiles(db,va,panel["pins"])
    groups=np.asarray([v for _,v in va])
    require(len(va)==9754 and len(np.unique(groups))==280,"validation_scope")
    _,summary=plan(groups,rankings(x,g,m,groups,panel,nq))
    require(all(stamp(p)==s and file_digest(p).hex()==sha[k] and stamp(p)==s
                for k,p,s in zip(("bliss","essentia"),paths,before))
            and file_digest(manifest).hex()==r["private_manifest_sha256"],"input_changed")
    return {"schema":"hq01c-local-pilot-feasibility-v1","status":"OBSERVED",
            "scope":"known_validation_new_label_pilot_feasibility_only",
            "dh01_sha256":DH_SHA,"nq03a_sha256":NQ_SHA,"seed":SEED,"top_k":DEPTH,
            "validation_tracks":len(va),"requested_unique_trials":TRIALS*len(CONTRASTS),
            "proposed_repeats_not_generated":8,"all_requested_trials_feasible":summary["selected_trials"]==TRIALS*len(CONTRASTS),
            **summary,"test_feature_rows_read":0,"audio_opened":False,"private_trial_manifest_written":False,
            "human_judgments_collected":False,"model_fitted":False,"source_bytes_unchanged":True}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("bliss-db","essentia-db","private-manifest","output"):
        p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--closed-snapshots-opt-in",action="store_true")
    p.add_argument("--feasibility-only-opt-in",action="store_true")
    a=p.parse_args()
    if not(a.closed_snapshots_opt_in and a.feasibility_only_opt_in):
        p.error("explicit feasibility-only and closed-snapshot opt-ins required")
    try:
        require(not a.output.exists() and not a.output.is_symlink(),"output_must_be_new")
        result=run(a.bliss_db,a.essentia_db,a.private_manifest)
        write_new(a.output,encoded(result))
        print("HQ-01C feasibility only:",result["selected_trials"],"/",result["requested_unique_trials"])
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError) as e:
        raise SystemExit("HQ-01C refused ("+type(e).__name__+"); inspect local inputs") from None

if __name__=="__main__":
    main()
