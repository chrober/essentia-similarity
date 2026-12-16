#!/usr/bin/env python3
"""FLR-03: validation-only exhaustive baseline retrieval; no teacher fitting."""
import argparse
from collections import Counter
from contextlib import closing
import itertools
import json
import os
from pathlib import Path
import sqlite3
import time
import numpy as np

from benchmark_independent_engines import BLISS_COLUMNS, exact_key, f32, valid_number, readonly, require, read_json, file_digest
from bliss_essentia_label_association import guarded_path, stamp, pinned_models, HEADS, head_row
from prepare_full_library_split import PROTOCOL, PARTS, write_new, encoded

VERSION = "wp3-flr03-validation-baselines-v1"
KS = (10,20,50)
METHODS = ("bliss_static_unit", "bliss_train_standardized",
           "genre_centered_cosine", "mood_centered_cosine", "equal_head_cost")
PAIRS = tuple(itertools.combinations(METHODS,2))

def load_manifest(report_path, manifest_path):
    r = read_json(report_path, 4*1024**2)
    require(r["schema"]=="wp3-flr02-split-report-v1" and r["status"]=="SPLIT_READY"
            and r["protocol"]==PROTOCOL and r["known_identity_edges_disjoint"]
            and r["flr01_exact_replay"], "qualified_split_required")
    require(file_digest(manifest_path).hex()==r["private_manifest_sha256"],"manifest_digest")
    m = read_json(manifest_path, 64*1024**2)
    require(file_digest(manifest_path).hex()==r["private_manifest_sha256"],"manifest_changed")
    require(m["schema"]=="wp3-flr02-private-manifest-v1" and m["protocol"]==PROTOCOL
            and m["seed"]==r["seed"] and m["snapshot_digests"]==r["snapshot_digests"]
            and m["flr01_report_sha256"]==r["flr01_report_sha256"],"manifest_binding")
    parts = {p:[] for p in PARTS}
    seen = set()
    groups = {}
    for row in m["tracks"]:
        k,p,g = row["key"],row["partition"],row["group"]
        require(exact_key(k) and k not in seen and p in parts and type(g) is int and g>=0,"manifest_row")
        seen.add(k)
        require(groups.setdefault(g,p)==p,"manifest_group_leakage")
        parts[p].append((k,g))
    for p in PARTS:
        require(len(parts[p])==r["partitions"][p]["tracks"]
                and len({g for k,g in parts[p]})==r["partitions"][p]["groups"],"manifest_partition_counts")
        parts[p].sort()
    require(len(seen)==r["matched_tracks"]-r["excluded_unverified_artist_album"],"manifest_total")
    return r,parts

def bliss_matrix(db, rows):
    sql = 'SELECT Ignore, '+', '.join('"'+x+'"' for x in BLISS_COLUMNS)+' FROM TracksV2 WHERE File=? COLLATE BINARY'
    values = []
    for key,_ in rows:
        hit = db.execute(sql,(key,)).fetchmany(2)
        require(len(hit)==1 and hit[0][0]!=1 and all(valid_number(x) for x in hit[0][1:]),"bliss_missing_or_invalid")
        values.append([f32(x) for x in hit[0][1:]])
    x = np.asarray(values,dtype=np.float64)
    require(x.shape==(len(rows),23) and np.isfinite(x).all(),"bliss_matrix_invalid")
    return x

def center_unit(x):
    z = x-x.mean(axis=1,keepdims=True)
    ss = np.sum(z*z,axis=1)
    valid = (ss/x.shape[1]>1e-10) & (ss>1e-12)
    z[valid] /= np.sqrt(ss[valid,None])
    z[~valid] = 0
    return z,valid

def top_order(cost, allowed, depth):
    # Stable cost ordering with exact-key ordinal tie break. Partitioning
    # the threshold first keeps all boundary ties eligible for deterministic sort.
    ids = np.flatnonzero(allowed)
    require(len(ids)>=depth,"insufficient_candidates")
    vals = cost[ids]
    cutoff = np.partition(vals,depth-1)[depth-1]
    pool = ids[vals<=cutoff]
    return pool[np.lexsort((pool,cost[pool]))[:depth]]

def fit_scaling(train):
    mu = train.mean(axis=0)
    sd = train.std(axis=0,ddof=0)
    require(np.isfinite(mu).all() and np.isfinite(sd).all() and (sd>1e-12).all(),"constant_training_coordinate")
    return mu,sd

def evaluate(train, bliss, genre, mood, group_ids, ks=KS, extra_weights=None, extra_transforms=None, direct_blends=None, reference_pairs=None):
    mu,sd = fit_scaling(train)
    g,vg = center_unit(genre)
    m,vm = center_unit(mood)
    common = vg & vm
    n = len(bliss)
    depth = max(ks)
    require(n>depth and common.sum()>depth,"insufficient_common_validation")
    group_ids = np.asarray(group_ids)
    unique_groups = np.unique(group_ids)
    extra_weights = extra_weights or {}
    extra_transforms = extra_transforms or {}
    direct_blends = direct_blends or {}
    methods = METHODS + tuple(extra_weights) + tuple(extra_transforms) + tuple(direct_blends)
    require(len(set(methods))==len(methods), "duplicate_method")
    pairs = tuple(itertools.combinations(methods, 2))
    if reference_pairs is not None:
        requested = set(reference_pairs)
        require(requested.issubset(pairs) and bool(requested),"invalid_reference_pairs")
        pairs = tuple(pair for pair in pairs if pair in requested)
    # Backward-compatible three-field spec uses original unit Bliss.
    # Four-field spec names an existing Bliss-only cost matrix.
    # A direct hybrid cannot be the base of another direct hybrid.
    bliss_bases=(METHODS[0],METHODS[1],*extra_weights,*extra_transforms)
    direct_specs=[]
    for spec in direct_blends.values():
        require(isinstance(spec,(tuple,list)) and len(spec) in (3,4),"invalid_direct_blend_spec")
        base,a,s0,s1=(METHODS[0],*spec) if len(spec)==3 else spec
        require(base in bliss_bases and np.isfinite([a,s0,s1]).all()
                and 0<=a<=1 and s0>0 and s1>0,"invalid_direct_blend")
        direct_specs.append((methods.index(base),a,s0,s1))
    scopes = ("all_other_tracks","other_identity_groups")
    acc = {s:{"queries":0,"groups":{},"sum":np.zeros((len(pairs),len(ks))),
              "same_group":np.zeros((len(methods),len(ks)))} for s in scopes}
    # Translation by the training mean preserves raw Euclidean geometry.
    raw = bliss-mu
    std = raw/sd
    extra = []
    for w in extra_weights.values():
        w = np.asarray(w,dtype=np.float64)
        require(w.shape==(23,) and np.isfinite(w).all() and (w>0).all(),"invalid_diagonal")
        extra.append(std*np.sqrt(w))
    for transform in extra_transforms.values():
        transform = np.asarray(transform,dtype=np.float64)
        require(transform.ndim==2 and transform.shape[0]==23 and 1<=transform.shape[1]<=23
                and np.isfinite(transform).all() and np.linalg.norm(transform)>0,"invalid_transform")
        extra.append(std@transform)
    coordinates = [raw,std,*extra]
    sq = [(a*a).sum(axis=1) for a in coordinates]
    for start in range(0,n,128):
        stop = min(start+128,n)
        gc = (1-np.clip(g[start:stop]@g.T,-1,1))/2
        mc = (1-np.clip(m[start:stop]@m.T,-1,1))/2
        distances = [np.maximum(0,sq[j][start:stop,None]+sq[j][None,:]-2*a[start:stop]@a.T)
                     for j,a in enumerate(coordinates)]
        tc=(gc+mc)/2
        mats = distances[:2]+[gc,mc,tc]+distances[2:]
        mats += [(1-a)*mats[j]/s0+a*tc/s1 for j,a,s0,s1 in direct_specs]
        for offset,i in enumerate(range(start,stop)):
            if not common[i]:
                continue
            for scope in scopes:
                allowed = common.copy()
                allowed[i] = False
                if scope=="other_identity_groups":
                    allowed &= group_ids!=group_ids[i]
                if allowed.sum()<depth:
                    continue
                orders = {name:top_order(mat[offset],allowed,depth) for name,mat in zip(methods,mats)}
                sets = {name:{k:set(order[:k]) for k in ks} for name,order in orders.items()}
                scores = np.asarray([[len(sets[a][k] & sets[b][k])/k
                                      for k in ks] for a,b in pairs])
                state=acc[scope]
                state["queries"]+=1
                state["sum"]+=scores
                gs=state["groups"].setdefault(int(group_ids[i]),[0,np.zeros_like(scores)])
                gs[0]+=1
                gs[1]+=scores
                state["same_group"]+=np.asarray([[np.mean(group_ids[orders[a][:k]]==group_ids[i])
                                                   for k in ks] for a in methods])
    result = {}
    for scope,state in acc.items():
        q=state["queries"]
        require(q>0,"no_evaluable_queries")
        gm=np.mean([v[1]/v[0] for v in state["groups"].values()],axis=0)
        qm=state["sum"]/q
        result[scope]={"queries":q,"requested_queries":n,"query_groups":len(state["groups"]),
            "requested_groups":len(unique_groups),
            "overlap":{a+"__"+b:{str(k):{"query_macro":float(qm[i,j]),"group_macro":float(gm[i,j])}
                                   for j,k in enumerate(ks)} for i,(a,b) in enumerate(pairs)},
            "same_group_neighbor_fraction_query_macro":{a:{str(k):float(state["same_group"][i,j]/q)
                for j,k in enumerate(ks)} for i,a in enumerate(methods)}}
    return {"validation_tracks":n,"genre_geometry_valid":int(vg.sum()),
            "mood_geometry_valid":int(vm.sum()),"common_geometry_valid":int(common.sum()),
            "scopes":result}

def run(bliss, feature, identity, library, association, split, manifest):
    start=time.perf_counter()
    r,parts=load_manifest(split,manifest)
    paths=[guarded_path(p) for p in (bliss,feature,identity,library)]
    require(not any(a.samefile(b) for i,a in enumerate(paths) for b in paths[i+1:]),"distinct_sources")
    before=[stamp(p) for p in paths]
    digests={k:file_digest(p).hex() for k,p in zip(("bliss","essentia","identity","library"),paths)}
    require(digests==r["snapshot_digests"],"source_digest")
    prior=read_json(association,4*1024**2)
    require(prior["schema"]=="bliss-essentia-label-association-v1" and prior["status"]=="PASS"
            and prior["snapshot_digests"]=={k:digests[k] for k in ("bliss","essentia")},"association_binding")
    pins={name:prior["models"][name]["model_key"] for name,_,_ in HEADS}
    train_rows,val_rows=parts["train"],parts["validation"]
    with closing(readonly(paths[0])) as db:
        train=bliss_matrix(db,train_rows)
        x=bliss_matrix(db,val_rows)
    profiles=[[],[]]
    with closing(readonly(paths[1])) as db:
        require(pinned_models(db,pins,True)==prior["models"],"model_binding")
        for key,_ in val_rows:
            heads=[head_row(db,key,name,cap,dim,pins[name])[0] for name,cap,dim in HEADS]
            require(all(h is not None for h in heads) and heads[0][1:]==heads[1][1:],"validation_head_state")
            for target,head in zip(profiles,heads):
                target.append(head[0])
    result=evaluate(train,x,*(np.asarray(p,dtype=np.float64) for p in profiles),[g for _,g in val_rows])
    for p,st,digest in zip(paths,before,digests.values()):
        require(stamp(p)==st and file_digest(p).hex()==digest and stamp(p)==st,"source_changed")
    require(file_digest(manifest).hex()==r["private_manifest_sha256"],"manifest_changed")
    return {"schema":VERSION,"status":"PASS","split_report_sha256":file_digest(split).hex(),
            "private_manifest_sha256":r["private_manifest_sha256"],"snapshot_digests":digests,
            "model_pins":pins,"training_tracks_for_standardization":len(train_rows),
            "calibration_feature_rows_read":0,"test_feature_rows_read":0,
            "methods":list(METHODS),"top_k":list(KS),"standardization_ddof":0,
            "source_bytes_unchanged":True,"teacher_model_fitted":False,
            "production_metric_selected":False,"human_quality_evaluated":False,
            "numpy_version":np.__version__,"elapsed_seconds":round(time.perf_counter()-start,3),
            **result}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("bliss-db","feature-db","repeat-identity-db","lyrion-library-db",
                 "association-report","split-report","private-manifest","output"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--closed-snapshots-opt-in",action="store_true")
    p.add_argument("--research-only-opt-in",action="store_true")
    a=p.parse_args()
    if not(a.closed_snapshots_opt_in and a.research_only_opt_in):
        p.error("closed snapshots and research-only opt-in required")
    try:
        require(not a.output.exists() and not a.output.is_symlink(),"output_must_be_new")
        r=run(a.bliss_db,a.feature_db,a.repeat_identity_db,a.lyrion_library_db,
              a.association_report,a.split_report,a.private_manifest)
        write_new(a.output,encoded(r))
        print("PASS: validation-only baseline retrieval; aggregate report only")
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError) as e:
        raise SystemExit("FLR-03 refused ("+type(e).__name__+")") from None

if __name__=="__main__":
    main()
