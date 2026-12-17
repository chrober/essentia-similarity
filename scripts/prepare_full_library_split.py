#!/usr/bin/env python3
"""FLR-02: deterministic conservative grouped split; no fitting or score access beyond cohort checks."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sqlite3

from audit_full_library_identity import audit, describe
from benchmark_independent_engines import require, read_json, file_digest

PROTOCOL = "wp3-flr02-conservative-60-10-15-15-v1"
PARTS = ("train", "calibration", "validation", "test")
PERCENT = (60, 10, 15, 15)
SEED = "20261216"
MIN_GROUPS = 20
TOLERANCE_PERCENT = 2

def components(rows):
    # Rows contain exact private keys and typed identity edges.
    keys = [key for key, _ in rows]
    require(len(set(keys)) == len(keys), "duplicate_key")
    parent = list(range(len(rows)))
    size = [1] * len(rows)
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    seen = {}
    for i, (_, edges) in enumerate(rows):
        require(bool(edges), "missing_edges")
        for edge in edges:
            j = seen.setdefault(edge, i)
            a, b = root(i), root(j)
            if a != b:
                if size[a] < size[b]:
                    a, b = b, a
                parent[b] = a
                size[a] += size[b]
    groups = {}
    for i, key in enumerate(keys):
        groups.setdefault(root(i), []).append(key)
    groups = [sorted(g) for g in groups.values()]
    return sorted(groups, key=lambda g: (-len(g),
        hashlib.sha256((SEED+"|"+g[0]).encode("utf-8")).hexdigest(), g[0]))

def allocate(groups):
    n = sum(map(len, groups))
    counts = [0]*len(PARTS)
    group_counts = [0]*len(PARTS)
    assignment = {}
    for i, group in enumerate(groups):
        # Largest group explicitly train; then largest outstanding target.
        j = 0 if i == 0 else max(range(len(PARTS)),
            key=lambda j: (PERCENT[j]*n-100*counts[j], -j))
        counts[j] += len(group)
        group_counts[j] += 1
        for key in group:
            require(key not in assignment, "duplicate_assignment")
            assignment[key] = (PARTS[j], i)
    summary = {p: {"tracks": counts[j], "groups": group_counts[j],
                    "target_percent": PERCENT[j],
                    "actual_percent": 100*counts[j]/n if n else None}
               for j,p in enumerate(PARTS)}
    ready = n > 0 and all(group_counts[j] >= MIN_GROUPS and
        abs(100*counts[j]-PERCENT[j]*n) <= TOLERANCE_PERCENT*n
        for j in range(len(PARTS)))
    return assignment, summary, ready

def check_edges(rows, assignment):
    require(set(assignment)=={key for key,_ in rows},"assignment_coverage")
    seen = {}
    for key, edges in rows:
        part, group = assignment[key]
        for edge in edges:
            require(seen.setdefault(edge,(part,group))==(part,group),"identity_leakage")

def prepare(bliss, feature, identity, library, association, prior):
    rows = []
    original = read_json(prior, 4*1024**2)
    replayed = audit(bliss, feature, identity, library, association, rows)
    require(replayed == original, "flr01_replay_mismatch")
    require(len(rows) == original["identity_counts"].get("verified_artist_album",0),
            "private_cohort_count_mismatch")
    groups = components(rows)
    assignment, summary, ready = allocate(groups)
    check_edges(rows,assignment)
    source = replayed["snapshot_digests"]
    report = {"schema":"wp3-flr02-split-report-v1",
              "status":"SPLIT_READY" if ready else "SPLIT_BLOCKED",
              "protocol":PROTOCOL,"seed":SEED,"flr01_exact_replay":True,
              "flr01_report_sha256":file_digest(prior).hex(),
              "snapshot_digests":source,
              "matched_tracks":replayed["matched_tracks"],
              "excluded_unverified_artist_album":replayed["unverified_artist_album_tracks"],
              "conservative_graph_with_lms_id_and_stored_audio_sha":describe(list(map(len,groups))),
              "partitions":summary,"largest_component_train_only":bool(groups),
              "known_identity_edges_disjoint":True,
              "min_groups_per_partition":MIN_GROUPS,"tolerance_percentage_points":TOLERANCE_PERCENT,
              "source_bytes_unchanged":True,"live_catalog_freshness_verified":False,
              "audio_identity_verified":False,"external_independent_test":False,
              "model_fitted":False,"private_manifest_sha256":None}
    manifest = None
    if ready:
        manifest = {"schema":"wp3-flr02-private-manifest-v1","protocol":PROTOCOL,
                    "seed":SEED,"snapshot_digests":source,
                    "flr01_report_sha256":report["flr01_report_sha256"],
                    "tracks":[{"key":k,"partition":p,"group":g}
                              for k,(p,g) in sorted(assignment.items())]}
    return report, manifest

def encoded(value):
    return (json.dumps(value,indent=2,ensure_ascii=True,allow_nan=False)+"\n").encode("utf-8")

def write_new(path, data):
    fd = os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as stream:
        stream.write(data)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("bliss-db","feature-db","repeat-identity-db","lyrion-library-db",
                 "association-report","flr01-report","private-manifest","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--closed-snapshots-opt-in",action="store_true")
    parser.add_argument("--research-only-opt-in",action="store_true")
    args = parser.parse_args()
    if not (args.closed_snapshots_opt_in and args.research_only_opt_in):
        parser.error("closed snapshots and research-only opt-in required")
    try:
        paths = (args.private_manifest,args.output)
        require(paths[0].resolve()!=paths[1].resolve() and
                all(not p.exists() and not p.is_symlink() for p in paths),"new_distinct_outputs_required")
        report,manifest = prepare(args.bliss_db,args.feature_db,args.repeat_identity_db,
                                   args.lyrion_library_db,args.association_report,args.flr01_report)
        if manifest is not None:
            data = encoded(manifest)
            write_new(args.private_manifest,data)
            report["private_manifest_sha256"] = hashlib.sha256(data).hexdigest()
        write_new(args.output,encoded(report))
        print(report["status"],"; aggregate report only; private manifest must remain local.")
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError) as exc:
        raise SystemExit("Split refused ("+type(exc).__name__+")") from None

if __name__ == "__main__":
    main()
