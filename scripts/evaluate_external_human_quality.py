#!/usr/bin/env python3
"""HQ-01A: frozen General panel on separately supplied external clip snapshots."""
import argparse
from collections import Counter
from contextlib import closing
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
import numpy as np
from benchmark_independent_engines import require, exact_key, file_digest, readonly, BLISS_COLUMNS, f32, valid_number
from bliss_essentia_label_association import guarded_path, stamp, pinned_models, HEADS, head_row
from evaluate_full_library_baselines import center_unit
from prepare_full_library_split import write_new, encoded

ROOT=Path(__file__).resolve().parents[1]
ARCHIVE=ROOT/"research/full-library-retrieval/data"
FLR_SHA="8732cb510447f88c54ba14c59913f03f683bcdf430f746915a947ddf067f55a5"
DH_SHA="176408cb5b3642e96ca39c6cee5840745163fd88d3a4af28e0564989437048f9"
ASSOC_SHA="1d1dc3463ebbf0d83f44cd7bbd46afb5deb51f8ae6356384acb27c7fe25073b8"
METHODS=("U","T","H25","H50","E")
ROLES=("ab","ac","bc")
DIMENSIONS=("overall_similarity","cultural_similarity","recommendation_level")
TOL=1e-12
LIMIT=16*1024**2

def digest(v):
    return isinstance(v,str) and re.fullmatch("[0-9a-f]{64}",v) is not None

def fields(obj,keys):
    return isinstance(obj,dict) and set(obj)==set(keys.split())

def unique(items):
    result={}
    for k,v in items:
        require(k not in result,"duplicate_json_key")
        result[k]=v
    return result

def read_bound(path,expected):
    require(digest(expected),"invalid_digest")
    with Path(path).open("rb") as f:
        raw=f.read(LIMIT+1)
    require(len(raw)<=LIMIT and hashlib.sha256(raw).hexdigest()==expected,"input_digest_or_bound")
    return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _: require(False,"nonfinite_json"))

def frozen():
    flr=read_bound(ARCHIVE/"flr-06.json",FLR_SHA)
    dh=read_bound(ARCHIVE/"dh-01.json",DH_SHA)
    assoc=read_bound(ROOT/"research/bliss-essentia-association/data/association.json",ASSOC_SHA)
    require(flr["status"]==dh["status"]==assoc["status"]=="PASS"
            and dh["flr06_report_sha256"]==FLR_SHA
            and dh["flr06_shared_replay_max_abs_error"]==0
            and flr["feature_columns"]==dh["feature_columns"]==list(BLISS_COLUMNS)
            and flr["model_pins"]==dh["model_pins"]
            and flr["flr07_provisional_shortlist"]["bliss_only"]=="blend_diagonal_track_weighted_a50",
            "frozen_panel_binding")
    sd=np.asarray(flr["training_std"],dtype=np.float64)
    t=np.asarray(flr["blend_models"]["blend_diagonal_track_weighted_a50"]["standardized_transform"],dtype=np.float64)
    require(sd.shape==(23,) and t.shape==(23,23) and np.isfinite(sd).all()
            and (sd>0).all() and np.isfinite(t).all()
            and np.array_equal(t,np.diag(np.diag(t))) and (np.diag(t)>0).all(),"frozen_transform")
    scales=[float(dh["calibration_scales"][n]) for n in ("bliss_static_unit","equal_head_cost")]
    require(all(math.isfinite(x) and x>0 for x in scales)
            and all(dh["calibration_scales"][n]==flr["calibration_scales"][n] for n in ("bliss_static_unit","equal_head_cost")),
            "frozen_scales")
    for n,a in (("direct_unit_bp250",.025),("direct_unit_bp500",.05)):
        v=dh["primary_endpoints"][n]
        require(v["base"]=="bliss_static_unit" and v["alpha"]==a and v["replay_control"] is False,"frozen_alpha")
    require({n:assoc["models"][n]["model_key"] for n,_,_ in HEADS}==flr["model_pins"],"frozen_model_pins")
    return {"multipliers":np.diag(t)/sd,"scales":scales,"pins":flr["model_pins"],
            "models":assoc["models"],"excluded_snapshots":dh["snapshot_digests"]}

def validate(m):
    require(fields(m,"schema source label_scope rights_and_clip_provenance_attested bliss_extractor_compatibility_attested snapshots tracks comparisons")
            and m["schema"]=="hq01-external-clip-manifest-v1"
            and m["source"] in ("mtt","ccmsim") and m["label_scope"]=="retrospective_external"
            and m["rights_and_clip_provenance_attested"] is True
            and m["bliss_extractor_compatibility_attested"] is True,"external_manifest_contract")
    require(fields(m["snapshots"],"bliss essentia") and all(digest(v) for v in m["snapshots"].values()),"snapshot_digest")
    tracks=m["tracks"]
    require(isinstance(tracks,list) and 2<=len(tracks)<=10000,"track_count")
    for t in tracks:
        require(fields(t,"clip_id key audio_sha256 bliss_audio_sha256") and exact_key(t["clip_id"])
                and exact_key(t["key"]) and digest(t["audio_sha256"])
                and t["bliss_audio_sha256"]==t["audio_sha256"],"track_identity_contract")
    require(len({t["clip_id"] for t in tracks})==len({t["key"] for t in tracks})==len(tracks),"duplicate_clip_or_key")
    seen=set()
    rows=m["comparisons"]
    require(isinstance(rows,list) and 1<=len(rows)<=10000,"comparison_count")
    for r in rows:
        if m["source"]=="mtt":
            require(fields(r,"a b c preferred_edge") and r["preferred_edge"] in (*ROLES,None),"triplet_contract")
            ids=[r[k] for k in ("a","b","c")]
        else:
            require(fields(r,"a b ratings") and fields(r["ratings"]," ".join(DIMENSIONS)),"pair_contract")
            require(all(x is None or valid_number(x) and 0<=x<=1 for x in r["ratings"].values()),"rating_range")
            ids=[r[k] for k in ("a","b")]
        require(all(type(i) is int and 0<=i<len(tracks) for i in ids) and len(set(ids))==len(ids),"comparison_indices")
        key=tuple(sorted(ids))
        require(key not in seen,"duplicate_comparison")
        seen.add(key)
    return m

def load_rows(bdb,edb,m,panel):
    require(pinned_models(edb,panel["pins"],True)==panel["models"],"model_metadata_mismatch")
    sql='SELECT Ignore, '+', '.join('"'+x+'"' for x in BLISS_COLUMNS)+' FROM TracksV2 WHERE File=? COLLATE BINARY'
    rows=[]
    reasons=Counter()
    for t in m["tracks"]:
        hit=bdb.execute(sql,(t["key"],)).fetchmany(2)
        require(len(hit)<=1,"ambiguous_bliss_key")
        b=None
        if not hit:
            reasons["bliss_missing"]+=1
        elif hit[0][0]==1:
            reasons["bliss_ignored"]+=1
        elif not all(valid_number(x) for x in hit[0][1:]):
            reasons["bliss_invalid"]+=1
        else:
            try:
                b=np.asarray([f32(x) for x in hit[0][1:]],dtype=np.float64)
                if not np.isfinite(b).all():
                    b=None
            except (OverflowError,ValueError):
                b=None
            if b is None:
                reasons["bliss_invalid"]+=1
        heads=[]
        for name,cap,n in HEADS:
            h,reason=head_row(edb,t["key"],name,cap,n,panel["pins"][name])
            if h is None:
                reasons[name+"_"+reason]+=1
            heads.append(h)
        e=None
        if all(h is not None for h in heads):
            # Essentia's recorded digest can be checked; the Bliss digest
            # is an external manifest attestation, not a column in TracksV2.
            if any(h[1]!=t["audio_sha256"] for h in heads) or heads[0][1:]!=heads[1][1:]:
                reasons["essentia_audio_or_state_mismatch"]+=1
            else:
                g,vg=center_unit(np.asarray([heads[0][0]],dtype=np.float64))
                mm,vm=center_unit(np.asarray([heads[1][0]],dtype=np.float64))
                if vg[0] and vm[0]:
                    e=np.concatenate((g[0],mm[0]))/np.sqrt(8.)
                else:
                    reasons["degenerate_teacher"]+=1
        rows.append((b,e))
    return rows,dict(sorted(reasons.items()))

def costs(x,y,panel):
    b=e=t=None
    if x[0] is not None and y[0] is not None:
        d=x[0]-y[0]
        b=float(d@d/panel["scales"][0])
        z=d*panel["multipliers"]
        t=float(z@z)
    if x[1] is not None and y[1] is not None:
        d=x[1]-y[1]
        e=float(d@d/panel["scales"][1])
    out={"U":b,"T":t,"H25":None,"H50":None,"E":e}
    if b is not None and e is not None:
        out["H25"]=.975*b+.025*e
        out["H50"]=.95*b+.05*e
    require(all(v is None or math.isfinite(v) and v>=0 for v in out.values()),"invalid_pair_cost")
    return out

def correct(preferred,values):
    i=ROLES.index(preferred)
    return all(values[i]+TOL<v for j,v in enumerate(values) if i!=j)

def midranks(xs):
    order=sorted(range(len(xs)),key=lambda i:xs[i])
    ranks=np.empty(len(xs),dtype=np.float64)
    start=0
    while start<len(order):
        end=start+1
        while end<len(order) and xs[order[end]]==xs[order[start]]:
            end+=1
        ranks[order[start:end]]=(start+end-1)/2.
        start=end
    return ranks

def rho(xs,ys):
    if len(xs)<2:
        return None
    a,b=midranks(xs),midranks(ys)
    a-=a.mean();b-=b.mean()
    den=float(np.linalg.norm(a)*np.linalg.norm(b))
    return None if den==0 else float(np.clip(a@b/den,-1,1))

def ratio(n,d):
    return n/d if d else None

def evaluate(m,rows,panel):
    comparisons=m["comparisons"]
    if m["source"]=="mtt":
        requested=len(comparisons)
        decisive=sum(r["preferred_edge"] is not None for r in comparisons)
        available=Counter(); successes=Counter(); matched=Counter()
        discord={n:{"wins_vs_U":0,"losses_vs_U":0} for n in METHODS if n!="U"}
        common=0
        for r in comparisons:
            a,b,c=(rows[r[k]] for k in ("a","b","c"))
            edges=[costs(a,b,panel),costs(a,c,panel),costs(b,c,panel)]
            if r["preferred_edge"] is None:
                continue
            votes={}
            for n in METHODS:
                v=[edge[n] for edge in edges]
                if all(x is not None for x in v):
                    available[n]+=1
                    votes[n]=correct(r["preferred_edge"],v)
                    successes[n]+=votes[n]
            if len(votes)==len(METHODS):
                common+=1
                for n,v in votes.items():
                    matched[n]+=v
                    if n!="U":
                        discord[n]["wins_vs_U"]+=v and not votes["U"]
                        discord[n]["losses_vs_U"]+=not v and votes["U"]
        return {"requested_triplets":requested,"decisive_triplets":decisive,
                "ambiguous_triplets":requested-decisive,"matched_decisive_triplets":common,
                "methods":{n:{"available_decisive":available[n],"missing_decisive":decisive-available[n],
                              "correct_available":successes[n],"accuracy_available":ratio(successes[n],available[n]),
                              "correct_fraction_all_decisive":ratio(successes[n],decisive),
                              "correct_matched":matched[n],"accuracy_matched":ratio(matched[n],common)}
                           for n in METHODS},"matched_discordance_vs_U":discord}
    dimensions={}
    pair_rows=[(r["ratings"],costs(rows[r["a"]],rows[r["b"]],panel)) for r in comparisons]
    for dim in DIMENSIONS:
        labeled=[(v[dim],c) for v,c in pair_rows if v[dim] is not None]
        matched=[(v,c) for v,c in labeled if all(c[n] is not None for n in METHODS)]
        per={}
        for n in METHODS:
            avail=[(v,-c[n]) for v,c in labeled if c[n] is not None]
            per[n]={"available_labeled":len(avail),"missing_labeled":len(labeled)-len(avail),
                    "spearman_available":rho([v for v,_ in avail],[s for _,s in avail]),
                    "spearman_matched":rho([v for v,_ in matched],[-c[n] for _,c in matched])}
        dimensions[dim]={"labeled_pairs":len(labeled),"unlabeled_pairs":len(pair_rows)-len(labeled),
                         "matched_labeled_pairs":len(matched),"methods":per}
    return {"requested_pairs":len(pair_rows),"dimensions":dimensions}

def run(bliss,essentia,manifest,manifest_sha):
    panel=frozen()
    m=validate(read_bound(manifest,manifest_sha))
    paths=[guarded_path(p) for p in (bliss,essentia)]
    require(not paths[0].samefile(paths[1]),"distinct_snapshots_required")
    before=[stamp(p) for p in paths]
    sha={k:file_digest(p).hex() for k,p in zip(("bliss","essentia"),paths)}
    require(sha==m["snapshots"] and not set(sha.values())&set(panel["excluded_snapshots"].values()),
            "external_snapshot_binding")
    with closing(readonly(paths[0])) as b, closing(readonly(paths[1])) as e:
        rows,reasons=load_rows(b,e,m,panel)
    result=evaluate(m,rows,panel)
    require(all(stamp(p)==s and file_digest(p).hex()==sha[k] and stamp(p)==s
                for k,p,s in zip(("bliss","essentia"),paths,before))
            and file_digest(Path(manifest)).hex()==manifest_sha,"input_changed")
    return {"schema":"hq01-external-human-evaluation-v1","status":"OBSERVED",
            "source":m["source"],"label_scope":m["label_scope"],"manifest_sha256":manifest_sha,
            "flr06_sha256":FLR_SHA,"dh01_sha256":DH_SHA,"association_sha256":ASSOC_SHA,
            "methods":list(METHODS),"requested_clips":len(rows),
            "bliss_available_clips":sum(b is not None for b,e in rows),
            "teacher_available_clips":sum(e is not None for b,e in rows),
            "both_available_clips":sum(b is not None and e is not None for b,e in rows),
            "unavailable_reason_counts":reasons,"evaluation":result,
            "rights_and_clip_provenance_operator_attested":True,
            "bliss_audio_identity_operator_attested_not_independently_verified":True,
            "original_flr_snapshots_refused":True,"external_cohort_independence_verified":False,
            "statistical_inference_performed":False,"model_fitted":False,
            "production_metric_selected":False,"source_bytes_unchanged":True}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("bliss-db","essentia-db","manifest","output"):
        p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--manifest-sha256",required=True)
    p.add_argument("--external-retrospective-opt-in",action="store_true")
    p.add_argument("--closed-snapshots-opt-in",action="store_true")
    a=p.parse_args()
    if not(a.external_retrospective_opt_in and a.closed_snapshots_opt_in):
        p.error("explicit external retrospective and closed snapshots opt-ins required")
    try:
        require(not a.output.exists() and not a.output.is_symlink(),"output_must_be_new")
        r=run(a.bliss_db,a.essentia_db,a.manifest,a.manifest_sha256)
        write_new(a.output,encoded(r))
        print("HQ-01A aggregate saved; retrospective evidence only; review before sharing.")
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError) as e:
        raise SystemExit("HQ-01A refused ("+type(e).__name__+"); inspect local inputs") from None

if __name__=="__main__":
    main()
