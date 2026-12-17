#!/usr/bin/env python3
"""Fictional-only two-head triplet learning qualification; no real fit.

Consumes exact native extractor request and private component report plus a
separately hashed manifest. Train only; validation descriptive; calibration
and sealed test labels withheld. No runtime metric or personal blending.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

SCHEMA = "essentia-fictional-triplet-manifest-v1"
PARTS = ("train", "calibration", "validation", "sealed_test")
EVALUATED_PARTS = ("train", "validation")
ROLES = ("ab", "ac", "bc")
GROUPS = ("artist_group", "album_group", "recording_group")
METRIC = "affine_centered_cosine_v1"
COMPONENTS = ("genre:"+METRIC, "moodtheme:"+METRIC)
PRIOR, TEMPERATURE, REGULARIZATION = 0.5, 0.2, 0.1
TIE_TOL = 1e-12
MAX_ROWS = 10000


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, "duplicate JSON key")
        out[key] = value
    return out


def read_json(path, limit):
    with Path(path).open("rb") as stream:
        raw = stream.read(limit+1)
    require(len(raw)<=limit, "input exceeds bound")
    return json.loads(raw, object_pairs_hook=no_duplicates,
                      parse_constant=lambda _: require(False, "nonfinite JSON value")), hashlib.sha256(raw).hexdigest()


def fields(obj, keys):
    return isinstance(obj, dict) and set(obj)==set(keys.split())


def text(value):
    return isinstance(value,str) and 0<len(value)<=4096 and bool(value.strip()) and "\0" not in value


def digest(value):
    return isinstance(value,str) and re.fullmatch("[a-f0-9]{64}",value) is not None


def number(value):
    return type(value) in (float,int) and math.isfinite(value)


def validate(request, request_sha, manifest, manifest_sha, report):
    require(fields(manifest,"schema scope protocol track_groups comparisons")
            and manifest["schema"]==SCHEMA and manifest["scope"]=="fictional_only"
            and manifest["protocol"]=="fixed-two-head-logistic-v1",
            "fictional preregistered manifest required")
    require(fields(request,"schema private_evaluation_opt_in closed_snapshot_opt_in experimental_preview_opt_in feature_database generation_sha256 source_provenance evaluation_manifest_sha256 heads tracks comparisons")
            and request["schema"]=="essentia-component-evaluation-v1"
            and request["private_evaluation_opt_in"] is True
            and request["closed_snapshot_opt_in"] is True
            and type(request["experimental_preview_opt_in"]) is bool
            and digest(request["generation_sha256"]) and text(request["source_provenance"])
            and request["evaluation_manifest_sha256"]==manifest_sha,
            "request/manifest binding mismatch")
    require(fields(report,"schema generation_sha256 request_sha256 source_provenance evaluation_manifest_sha256 evaluation_manifest_bytes_verified experimental_preview_opt_in heads rows")
            and report["schema"]=="essentia-private-components-v1"
            and report["request_sha256"]==request_sha
            and report["evaluation_manifest_sha256"]==manifest_sha
            and report["evaluation_manifest_bytes_verified"] is False
            and all(report[k]==request[k] for k in ("generation_sha256","source_provenance","heads","experimental_preview_opt_in")),
            "native report binding mismatch")
    heads=request["heads"]
    require(isinstance(heads,dict) and set(heads)=={"genre","moodtheme"}, "two fixed heads required")
    for name,n in (("genre",87),("moodtheme",56)):
        h=heads[name]
        require(fields(h,"model_key labels preprocessing_version aggregation metrics")
                and all(text(h[k]) for k in ("model_key","preprocessing_version","aggregation"))
                and isinstance(h["labels"],list) and len(h["labels"])==n
                and all(text(x) for x in h["labels"]) and len(set(h["labels"]))==n
                and h["metrics"]==[METRIC], "fixed geometry and ordered labels required")
    tracks=request["tracks"]
    groups=manifest["track_groups"]
    require(isinstance(tracks,list) and 1<=len(tracks)<=MAX_ROWS
            and all(text(k) for k in tracks) and len(set(tracks))==len(tracks)
            and isinstance(groups,list) and len(groups)==len(tracks), "track group coverage mismatch")
    for i,g in enumerate(groups):
        require(fields(g,"track_index artist_group album_group recording_group")
                and type(g["track_index"]) is int and g["track_index"]==i
                and all(text(g[k]) for k in GROUPS), "missing exact group mapping")
    comparisons=request["comparisons"]
    votes=manifest["comparisons"]
    rows=report["rows"]
    require(isinstance(comparisons,list) and 1<=len(comparisons)<=MAX_ROWS
            and isinstance(votes,list) and isinstance(rows,list)
            and len(comparisons)==len(votes)==len(rows), "ordinal coverage mismatch")
    # Direct group ownership enforces all connected components: no track,
    # artist, album, recording or triplet can touch different partitions.
    ownership={}
    counts={p:0 for p in PARTS}
    data={p:[] for p in EVALUATED_PARTS}
    for i,(cmp,vote,row) in enumerate(zip(comparisons,votes,rows)):
        require(fields(cmp,"kind a b c") and cmp["kind"]=="triplet", "triplets only")
        idx=[cmp[k] for k in ("a","b","c")]
        require(all(type(j) is int and 0<=j<len(tracks) for j in idx)
                and len(set(idx))==3, "invalid triplet indices")
        require(fields(vote,"ordinal a b c partition preferred_edge")
                and type(vote["ordinal"]) is int and vote["ordinal"]==i
                and all(type(vote[k]) is int and vote[k]==cmp[k] for k in ("a","b","c"))
                and vote["partition"] in PARTS, "manifest ordinal/role mismatch")
        part=vote["partition"]
        preferred=vote["preferred_edge"]
        require(preferred in ROLES if part in EVALUATED_PARTS else preferred is None,
                "calibration/test labels must be withheld")
        counts[part]+=1
        for j in idx:
            for field,value in [("track",j)]+[(k,groups[j][k]) for k in GROUPS]:
                require(ownership.setdefault((field,value),part)==part,
                        "cross-partition track or group leakage")
        require(fields(row,"ordinal kind edges") and type(row["ordinal"]) is int
                and row["ordinal"]==i and row["kind"]=="triplet"
                and isinstance(row["edges"],list) and len(row["edges"])==3,
                "native row mismatch")
        # Reserved groups are bound and structurally mapped, not evaluated.
        costs={}
        for role,edge in zip(ROLES,row["edges"]):
            require(fields(edge,"role components") and edge["role"]==role
                    and isinstance(edge["components"],dict)
                    and set(edge["components"])==set(COMPONENTS), "native edge mismatch")
            values=[]
            for key in COMPONENTS:
                c=edge["components"][key]
                require(fields(c,"cost left_issue right_issue metric_issue"),"invalid component")
                if part not in EVALUATED_PARTS:
                    continue
                x=c["cost"]
                issues=[c[k] for k in ("left_issue","right_issue","metric_issue")]
                require(all(issue is None or text(issue) for issue in issues), "invalid issue")
                require((x is None and any(issue is not None for issue in issues))
                        or (number(x) and 0<=x<=1 and all(issue is None for issue in issues)),
                        "invalid cost or missingness")
                values.append(x)
            if part in EVALUATED_PARTS:
                costs[role]=tuple(values)
        if part in EVALUATED_PARTS:
            data[part].append((preferred,costs))
    require(all(counts.values()),"four nonempty disjoint partitions required")
    require(all(("track",i) in ownership for i in range(len(tracks))),"unused track metadata")
    return counts,data


def complete(row, head=None):
    return all(v is not None for pair in row[1].values()
               for v in (pair if head is None else (pair[head],)))


def constraints(rows):
    for preferred,costs in rows:
        gp,mp=costs[preferred]
        for role in ROLES:
            if role!=preferred:
                gn,mn=costs[role]
                yield gp-gn,mp-mn


def softplus(x):
    return max(0.0,x)+math.log1p(math.exp(-abs(x)))


def objective(weight, pairs):
    return math.fsum(softplus((weight*g+(1-weight)*m)/TEMPERATURE)
                     for g,m in pairs)/len(pairs)+REGULARIZATION*(weight-PRIOR)**2


def fit(rows):
    pairs=tuple(constraints(rows))
    require(bool(pairs),"no complete training triplets")
    def gradient(w):
        return math.fsum((g-m)/TEMPERATURE/(1+math.exp(-(w*g+(1-w)*m)/TEMPERATURE))
                         for g,m in pairs)/len(pairs)+2*REGULARIZATION*(w-PRIOR)
    # Strictly convex with positive L2 regularization; deterministic bounded
    # scalar bisection, no model selection or holdout tuning.
    if gradient(0)>=0:
        weight=0.0
    elif gradient(1)<=0:
        weight=1.0
    else:
        lo,hi=0.0,1.0
        for _ in range(60):
            mid=(lo+hi)/2
            if gradient(mid)>0:
                hi=mid
            else:
                lo=mid
        weight=(lo+hi)/2
    require(objective(weight,pairs)<=objective(PRIOR,pairs)+1e-14,"optimizer failed")
    return weight,objective(weight,pairs),objective(PRIOR,pairs)


def score(rows, weight, requested):
    correct=ties=0
    for preferred,costs in rows:
        distances={r:weight*g+(1-weight)*m for r,(g,m) in costs.items()}
        margin=min(distances[r]-distances[preferred] for r in ROLES if r!=preferred)
        correct+=margin>TIE_TOL
        ties+=abs(margin)<=TIE_TOL
    return {"correct":correct,"ties_as_incorrect":ties,"scorable":len(rows),
            "requested":requested,"accuracy_matched":correct/len(rows) if rows else None,
            "correct_fraction_all_requested":correct/requested}


def run(request_path,manifest_path,report_path):
    request,rsha=read_json(request_path,32*1024*1024)
    manifest,msha=read_json(manifest_path,32*1024*1024)
    report,_=read_json(report_path,64*1024*1024)
    counts,data=validate(request,rsha,manifest,msha,report)
    matched={p:[r for r in data[p] if complete(r)] for p in data}
    require(all(matched[p] for p in EVALUATED_PARTS),
            "train and validation need complete dual-head coverage")
    w,loss,prior_loss=fit(matched["train"])
    metrics={}
    for part in EVALUATED_PARTS:
        metrics[part]={"requested":counts[part],"dual_head_complete":len(matched[part]),
                       "genre_complete":sum(complete(r,0) for r in data[part]),
                       "moodtheme_complete":sum(complete(r,1) for r in data[part]),
                       "matched_comparators":{name:score(matched[part],value,counts[part])
                           for name,value in (("genre_only",1.0),("moodtheme_only",0.0),
                                              ("equal_weight",PRIOR),("fitted",w))}}
    return {"schema":"essentia-fictional-two-head-learning-v1","status":"PASS",
            "fictional_only":True,"geometry":METRIC,"prior_genre_weight":PRIOR,
            "temperature":TEMPERATURE,"regularization":REGULARIZATION,
            "fitted_genre_weight":w,"fitted_moodtheme_weight":1-w,
            "training_objective":loss,"equal_weight_training_objective":prior_loss,
            "partition_counts":counts,"group_disjoint_verified":True,
            "manifest_request_report_binding_verified":True,
            "source_provenance_independently_verified":False,
            "calibration_performed":False,"sealed_test_evaluated":False,
            "validation_used_for_fitting":False,"production_metric_selected":False,
            "personal_model_eligible":False,"metrics":metrics}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("request","manifest","private-components"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--fictional-only-opt-in",action="store_true")
    args=p.parse_args()
    if not args.fictional_only_opt_in:
        p.error("fictional-only research opt-in required")
    try:
        result=run(args.request,args.manifest,args.private_components)
    except (ValueError,TypeError,KeyError,OverflowError,OSError) as exc:
        # Never echo identifiers, paths, input contents or arbitrary JSON.
        raise SystemExit("Fictional learning qualification refused ("+type(exc).__name__+")") from None
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
