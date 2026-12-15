#!/usr/bin/env python3
"""WP3: descriptive, same-key Bliss23 / Essentia label association.

Closed snapshots only. No audio, new inference, human labels, model fitting
or significance tests. Full matched dual-head cohort, not a held-out study.
"""
import argparse
from array import array
from collections import Counter
from contextlib import closing
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import struct
import time

from benchmark_independent_engines import (
    BLISS_COLUMNS, BenchmarkRefusal, exact_key, file_digest, frozen_path,
    load_bliss, readonly, require,
)

HEADS = (("genre", "genre", 87), ("moodtheme", "mood_theme", 56))
LIMIT = 2 * 1024**3


def guarded_path(path):
    p = Path(path).absolute()
    require(not p.is_symlink(), "symlink_input")
    p = frozen_path(p)
    for suffix in ("-wal", "-shm", "-journal"):
        require(not Path(str(p)+suffix).is_symlink(), "sqlite_companion_symlink")
    require(0 < p.stat().st_size <= LIMIT, "snapshot_size_out_of_bounds")
    return p


def stamp(path):
    require(guarded_path(path)==path, "snapshot_path_changed")
    s=path.stat()
    return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns


def pinned_models(db,pins,preview):
    require(db.execute("PRAGMA user_version").fetchone()==(3,), "schema_v3_required")
    result={}
    for name,_,dim in HEADS:
        pin=pins[name]
        require(isinstance(pin,str) and re.fullmatch(r"[A-Za-z0-9._:-]{1,128}",pin),
                "invalid_model_pin")
        rows=db.execute("""SELECT model_key,preprocessing_version,aggregation,classes_json,
                                 validated_against_essentia
                            FROM feature_models WHERE model_key=? COLLATE BINARY""",(pin,)).fetchmany(2)
        require(len(rows)==1,"missing_or_duplicate_pinned_model")
        key,pre,agg,raw,validated=rows[0]
        require(key==pin and isinstance(pre,str) and 0<len(pre)<=256
                and isinstance(agg,str) and 0<len(agg)<=256
                and isinstance(raw,str) and len(raw)<=131072
                and type(validated) is int and validated in (0,1),
                "invalid_model_metadata")
        require(validated==1 or preview,"explicit_preview_required")
        labels=json.loads(raw)
        require(isinstance(labels,list) and len(labels)==dim and
                all(isinstance(s,str) and 0<len(s)<=512 and "\0" not in s for s in labels)
                and len(set(labels))==dim,"invalid_ordered_labels")
        result[name]={"model_key":key,"preprocessing_version":pre,
                      "aggregation":agg,"validated_against_essentia":bool(validated),
                      "labels":labels}
    require(pins["genre"]!=pins["moodtheme"],"distinct_model_pins_required")
    return result


def head_row(db,key,name,cap,dim,pin):
    rows=db.execute("""SELECT t.capability,t.model_key,t.audio_sha256,t.scores_f32_le,
                              s.model_key,s.file_size
                         FROM feature_tracks t LEFT JOIN feature_track_state s
                           ON s.track_file=t.track_file COLLATE BINARY
                          AND s.model_id=t.model_id COLLATE BINARY
                        WHERE t.track_file=? COLLATE BINARY AND t.model_id=? COLLATE BINARY""",
                    (key,name)).fetchmany(2)
    if not rows:
        return None,"feature_missing"
    require(len(rows)==1,"ambiguous_feature_or_state_key")
    capability,model,sha,raw,state,size=rows[0]
    if capability!=cap or model!=pin:
        return None,"capability_or_model_pin_mismatch"
    if state!=pin or type(size) is not int or size<=0:
        return None,"state_missing_or_incompatible"
    if not isinstance(sha,str) or not re.fullmatch("[a-f0-9]{64}",sha):
        return None,"audio_digest_invalid"
    if not isinstance(raw,bytes) or len(raw)!=4*dim:
        return None,"invalid_feature_blob"
    scores=struct.unpack("<"+"f"*dim,raw)
    if not all(math.isfinite(x) and 0<=x<=1 for x in scores):
        return None,"invalid_feature_values"
    return (scores,sha,size),None


def standardize(values):
    # Stable two-pass centering; keep array('d') memory bounded. Pearson
    # requires only centered unit-L2 coordinates, not sample variance.
    if min(values)==max(values):
        return False
    mean=math.fsum(values)/len(values)
    norm=math.sqrt(math.fsum((x-mean)**2 for x in values))
    require(math.isfinite(norm) and norm>0,"invalid_column_norm")
    for i,x in enumerate(values):
        values[i]=(x-mean)/norm
    return True


def association(bliss_path,feature_path,pins,preview=False,diagnostics=None):
    started=time.perf_counter()
    bliss,feature=map(guarded_path,(bliss_path,feature_path))
    require(not bliss.samefile(feature),"distinct_databases_required")
    paths=(bliss,feature)
    stamps={p:stamp(p) for p in paths}
    hashes={p:file_digest(p) for p in paths}
    eligible,ignored,vectors,bliss_counts=load_bliss(bliss,(1.0,)*23)
    require(len(eligible)>=2,"insufficient_bliss_catalog")
    cols=[array("d") for _ in range(23+87+56)]
    per_head={name:Counter() for name,_,_ in HEADS}
    coverage=Counter()
    with closing(readonly(feature)) as db:
        models=pinned_models(db,pins,preview)
        for key in sorted(eligible):
            heads=[]
            for name,cap,dim in HEADS:
                value,issue=head_row(db,key,name,cap,dim,pins[name])
                per_head[name][issue or "available"]+=1
                heads.append(value)
            # Same-key and both current stored state rows are necessary, not
            # sufficient for same historical audio as Bliss. Never open audio.
            both=all(v is not None for v in heads)
            conflict=both and heads[0][1:]!=heads[1][1:]
            coverage["dual_head_state_conflict" if conflict else
                     "dual_head_available" if both else
                     "one_head_available" if any(v is not None for v in heads) else
                     "no_head_available"]+=1
            if conflict or not both or key not in vectors:
                continue
            for column,x in zip(cols,(*vectors[key],*heads[0][0],*heads[1][0])):
                column.append(x)
            coverage["matched_bliss_and_both_heads"]+=1
    n=coverage["matched_bliss_and_both_heads"]
    require(n>=2,"insufficient_matched_dual_head_rows")
    del vectors,eligible
    extra = diagnostics(cols, models) if diagnostics is not None else None
    nonconstant=[standardize(c) for c in cols]
    offset=23
    matrices={}
    for name,_,dim in HEADS:
        # Fixed row/column order. No winner selection, p-values or fitted
        # coefficient. All correlations have one identical denominator.
        matrices[name]=[
            [max(-1.0,min(1.0,math.fsum(x*y for x,y in zip(cols[i],cols[j]))))
                if nonconstant[i] and nonconstant[j] else None
             for j in range(offset,offset+dim)]
            for i in range(23)]
        offset+=dim
    for p in paths:
        require(stamp(p)==stamps[p] and file_digest(p)==hashes[p] and stamp(p)==stamps[p],
                "source_database_changed")
    result = {"schema":"bliss-essentia-label-association-v1","status":"PASS",
            "scope":"descriptive_exact_key_matched_library_not_independent_holdout",
            "bliss_catalog":{"nonignored":sum(coverage[k] for k in (
                "dual_head_state_conflict","dual_head_available","one_head_available","no_head_available")),
                "ignored":len(ignored),"invalid_vector":bliss_counts["invalid_bliss_vector"]},
            "head_coverage":{name:dict(counts) for name,counts in per_head.items()},
            "matched_coverage":dict(coverage),"matched_track_count":n,
            "bliss_columns":list(BLISS_COLUMNS),"models":models,
            "pearson_rows_bliss_columns_essentia_labels":matrices,
            "source_bytes_unchanged":True,
            "snapshot_digests":{"bliss":hashes[bliss].hex(),"essentia":hashes[feature].hex()},
            "audio_identity_verified":False,"catalog_generation_verified":False,
            "analyser_attempt_provenance_verified":False,
            "artist_album_recording_groups_verified":False,"human_labels_used":False,
            "statistical_inference_performed":False,"model_fitted":False,
            "production_metric_selected":False,
            "elapsed_seconds":round(time.perf_counter()-started,3)}
    if diagnostics is not None:
        result["diagnostics"] = extra
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for flag in ("bliss-db","feature-db","output"):
        parser.add_argument("--"+flag,type=Path,required=True)
    for head,_,_ in HEADS:
        parser.add_argument("--"+head+"-model-key",required=True)
    parser.add_argument("--closed-snapshots-opt-in",action="store_true")
    parser.add_argument("--experimental-preview-opt-in",action="store_true")
    parser.add_argument("--research-only-opt-in",action="store_true")
    args=parser.parse_args()
    if not args.closed_snapshots_opt_in or not args.research_only_opt_in:
        parser.error("closed snapshots and research-only opt-in required")
    try:
        out=args.output.absolute()
        require(not out.exists() and not out.is_symlink(),"output_must_be_new")
        result=association(args.bliss_db,args.feature_db,
            {"genre":args.genre_model_key,"moodtheme":args.moodtheme_model_key},
            args.experimental_preview_opt_in)
        data=(json.dumps(result,indent=2,allow_nan=False)+"\n").encode()
        fd=os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as stream:
            stream.write(data)
        print("PASS: descriptive association; matched tracks =",result["matched_track_count"])
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError,struct.error) as exc:
        # Never output private keys, paths, raw values, or arbitrary errors.
        raise SystemExit("Association refused ("+type(exc).__name__+")") from None


if __name__=="__main__":
    main()
