#!/usr/bin/env python3
"""WP3 full-library identity availability audit, aggregate only, no fitting."""
import argparse
from collections import Counter
from contextlib import closing, ExitStack
import json
import os
from pathlib import Path
import re
import sqlite3

from benchmark_independent_engines import load_bliss, readonly, require, file_digest, read_json
from bliss_essentia_label_association import guarded_path, stamp, pinned_models, HEADS, head_row

MBID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
UNKNOWN = ("recording_unknown", "")

def valid_text(v):
    return isinstance(v, str) and bool(v.strip()) and "\0" not in v

def component_sizes(rows, conservative):
    # All artist roles, album and recording are typed namespaces.
    parent = list(range(len(rows)))
    size = [1] * len(rows)
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    seen = {}
    for i, identities in enumerate(rows):
        for identity in identities:
            if identity == UNKNOWN and not conservative:
                continue
            j = seen.setdefault(identity, i)
            a, b = root(i), root(j)
            if a != b:
                if size[a] < size[b]:
                    a, b = b, a
                parent[b] = a
                size[a] += size[b]
    return sorted(Counter(root(i) for i in range(len(rows))).values(), reverse=True)

def describe(sizes):
    n = sum(sizes)
    return {"components": len(sizes), "tracks": n,
            "largest_component_tracks": sizes[0] if sizes else 0,
            "largest_component_fraction": sizes[0]/n if n else None,
            "top_five_component_tracks": sum(sizes[:5]),
            "singleton_components": sizes.count(1),
            "components_at_least_50_tracks": sum(s >= 50 for s in sizes),
            "components_at_least_1000_tracks": sum(s >= 1000 for s in sizes)}

def identity_rows(keys, snapshot, library, verified=None):
    for db, table, needed in (
        (snapshot,"metadata",{"key","value"}),
        (snapshot,"track_identity",{"database_file","lms_track_id","lms_urlmd5","recording_mbid"}),
        (snapshot,"track_artist_identity",{"database_file","role","canonical_key"}),
        (library,"tracks",{"id","urlmd5","musicbrainz_id","album","remote","audio"}),
        (library,"albums",{"id"})):
        require(needed <= {r[1] for r in db.execute("PRAGMA table_info("+table+")")}, "identity_schema")
    def meta(key):
        rows = snapshot.execute("SELECT value FROM metadata WHERE key=?", (key,)).fetchmany(2)
        require(len(rows)==1,"identity_metadata")
        return rows[0][0]
    require(meta("schema_identity")=="lyrion-track-identities-v1","snapshot_schema")
    scan, roots = str(meta("lms_scan_time")), meta("media_roots_identity")
    require(scan.isdigit() and int(scan)>0 and isinstance(roots,str)
            and re.fullmatch("[a-fA-F0-9]{64}", roots), "snapshot_metadata")
    counts = Counter()
    rows = []
    for key in keys:
        hits = snapshot.execute("SELECT lms_track_id,lms_urlmd5,recording_mbid FROM track_identity WHERE database_file=? COLLATE BINARY",(key,)).fetchmany(2)
        if len(hits)!=1:
            counts["missing_or_ambiguous_snapshot_key"] += 1
            continue
        tid, md5, rec = hits[0]
        if type(tid) is not int or not valid_text(md5):
            counts["invalid_snapshot_identity"] += 1
            continue
        hit = library.execute("SELECT id,urlmd5,musicbrainz_id,album,remote,audio FROM tracks WHERE id=?",(tid,)).fetchmany(2)
        if len(hit)!=1:
            counts["missing_or_ambiguous_lms_track"] += 1
            continue
        lid,lmd5,lrec,album,remote,audio = hit[0]
        if lid!=tid or lmd5!=md5 or remote!=0 or audio!=1 or (rec is not None and rec!=lrec):
            counts["lms_identity_mismatch"] += 1
            continue
        if type(album) is not int or len(library.execute("SELECT id FROM albums WHERE id=?",(album,)).fetchmany(2))!=1:
            counts["missing_or_ambiguous_album"] += 1
            continue
        credits = [r[0] for r in snapshot.execute("SELECT canonical_key FROM track_artist_identity WHERE database_file=? COLLATE BINARY AND role IN ('ARTIST','TRACKARTIST')",(key,))]
        if not credits or not all(valid_text(c) for c in credits):
            counts["missing_or_invalid_artist_credit"] += 1
            continue
        mbid = lrec.strip().lower() if valid_text(lrec) else ""
        known = bool(MBID.fullmatch(mbid))
        counts["recording_mbid_available" if known else "recording_mbid_unavailable"] += 1
        counts["verified_artist_album"] += 1
        rows.append([*(("artist", c) for c in sorted(set(credits))), ("album", album),
                     ("recording", mbid) if known else UNKNOWN])
        if verified is not None:
            verified.append((key, tid, rows[-1]))
    return rows, dict(counts)

def audit(bliss, feature, snapshot, library, association, private_rows=None):
    paths = [guarded_path(p) for p in (bliss, feature, snapshot, library)]
    require(not any(a.samefile(b) for i,a in enumerate(paths) for b in paths[i+1:]),"distinct_sources")
    before = [stamp(p) for p in paths]
    digests = [file_digest(p).hex() for p in paths]
    report = read_json(association, 4*1024**2)
    require(report["schema"]=="bliss-essentia-label-association-v1" and report["status"]=="PASS","association_report_required")
    require(report["snapshot_digests"]==dict(zip(("bliss","essentia"),digests[:2])),"association_snapshot_mismatch")
    pins = {name:report["models"][name]["model_key"] for name,_,_ in HEADS}
    eligible, ignored, vectors, counts = load_bliss(paths[0],(1.,)*23)
    keys = []
    stored_audio = {} if private_rows is not None else None
    verified = [] if private_rows is not None else None
    with ExitStack() as stack:
        f,s,l = [stack.enter_context(closing(readonly(p))) for p in paths[1:]]
        require(pinned_models(f,pins,True)==report["models"],"association_models_mismatch")
        for key in sorted(eligible):
            heads = [head_row(f,key,name,cap,dim,pins[name])[0] for name,cap,dim in HEADS]
            if key in vectors and all(v is not None for v in heads) and heads[0][1:]==heads[1][1:]:
                keys.append(key)
                if stored_audio is not None:
                    stored_audio[key] = heads[0][1]
        require(len(keys)==report["matched_track_count"] and len(eligible)==report["bliss_catalog"]["nonignored"],"association_cohort_mismatch")
        rows, identity = identity_rows(keys,s,l,verified)
    for p, st, digest in zip(paths,before,digests):
        require(stamp(p)==st and file_digest(p).hex()==digest and stamp(p)==st,"source_changed")
    if private_rows is not None:
        private_rows.extend((key, [*edges, ('lms_track',tid), ('stored_audio_sha256',stored_audio[key])])
                            for key,tid,edges in verified)
    strict = describe(component_sizes(rows,True))
    observed = describe(component_sizes(rows,False))
    return {"schema":"wp3-full-library-identity-audit-v1","status":"AUDIT_COMPLETE",
            "matched_tracks":len(keys),"identity_counts":identity,
            "unverified_artist_album_tracks":len(keys)-len(rows),
            "conservative_shared_unknown_recording":strict,
            "observed_recordings_only_optimistic_diagnostic":observed,
            "source_bytes_unchanged":True,
            "snapshot_digests":dict(zip(("bliss","essentia","identity","library"),digests)),
            "live_catalog_freshness_verified":False,"audio_identity_verified":False,
            "group_split_qualified":False,"model_fitted":False,"private_track_keys_exported":False}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("bliss-db","feature-db","repeat-identity-db","lyrion-library-db","association-report","output"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--closed-snapshots-opt-in",action="store_true")
    p.add_argument("--research-only-opt-in",action="store_true")
    a = p.parse_args()
    if not (a.closed_snapshots_opt_in and a.research_only_opt_in):
        p.error("closed snapshots and research-only opt-in required")
    try:
        require(not a.output.exists() and not a.output.is_symlink(),"output_must_be_new")
        r = audit(a.bliss_db,a.feature_db,a.repeat_identity_db,a.lyrion_library_db,a.association_report)
        fd = os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(r,f,indent=2,allow_nan=False)
            f.write("\n")
        print("AUDIT_COMPLETE; matched:",r["matched_tracks"],"verified artist/album:",r["identity_counts"].get("verified_artist_album",0))
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError) as e:
        raise SystemExit("Identity audit refused ("+type(e).__name__+")") from None

if __name__=="__main__":
    main()
