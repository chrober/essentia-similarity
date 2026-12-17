#!/usr/bin/env python3
"""Offline static Bliss geometry versus actual Rust Essentia exact retrieval.

No network, audio decoding, new analysis, queue changes or private uploads.
Inputs must be frozen local SQLite snapshots and a trusted private directory.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import closing
import hashlib
import heapq
import itertools
import json
import math
import os
from pathlib import Path
import sqlite3
import statistics
import struct
import subprocess
import sys
import tempfile
import time

BLISS_COLUMNS = (
    "Tempo", "Zcr", "MeanSpectralCentroid", "StdDevSpectralCentroid",
    "MeanSpectralRolloff", "StdDevSpectralRolloff",
    "MeanSpectralFlatness", "StdDevSpectralFlatness",
    "MeanLoudness", "StdDevLoudness",
    *(f"Chroma{i}" for i in range(1, 14)),
)
HEADS = ("genre", "moodtheme")
METRICS = ("affine_cosine_v1", "affine_centered_cosine_v1", "weighted_jaccard_v1")
BLISS = "bliss_static_squared_euclidean"
METHODS = (BLISS, *(f"{h}:{m}" for h in HEADS for m in METRICS))
G_CC = "genre:affine_centered_cosine_v1"
M_CC = "moodtheme:affine_centered_cosine_v1"
# Fixed, unfitted weights; equal total weight per engine in the three-way arms.
FUSIONS = {
    "genre_mood_midrank_mean_v1": ("midrank", ((G_CC, .5), (M_CC, .5))),
    "genre_mood_minmax_mean_v1": ("minmax", ((G_CC, .5), (M_CC, .5))),
    "bliss_genre_mood_midrank_mean_v1": ("midrank", ((BLISS, .5), (G_CC, .25), (M_CC, .25))),
    "bliss_genre_mood_minmax_mean_v1": ("minmax", ((BLISS, .5), (G_CC, .25), (M_CC, .25))),
}
# Each turn admits one new ordinal; duplicates consume source reads, not budget.
POOL_SCHEDULES = {
    "bliss_only_v1": (BLISS,),
    "genre_only_v1": (G_CC,),
    "mood_only_v1": (M_CC,),
    "essentia_interleave_v1": (G_CC, M_CC),
    "hybrid_interleave_v1": (BLISS, G_CC, BLISS, M_CC),
}
POOL_TARGETS = (BLISS, G_CC, M_CC, *FUSIONS)
MAX_KEYS = 250_000
MAX_INPUT = 64 * 1024 * 1024


class BenchmarkRefusal(ValueError):
    """Only trusted fixed diagnostic codes, never private input strings."""


def require(condition, code):
    if not condition:
        raise BenchmarkRefusal(code)


def checked(stage, fn, *args):
    try:
        return fn(*args)
    except BenchmarkRefusal as exc:
        raise BenchmarkRefusal(f"{stage}: {exc}") from None
    except (OSError, ValueError, TypeError, sqlite3.Error, OverflowError,
            struct.error, subprocess.SubprocessError) as exc:
        raise BenchmarkRefusal(f"{stage}: {type(exc).__name__}") from None


def exact_key(key):
    return isinstance(key, str) and 0 < len(key.encode("utf-8")) <= 4096 and "\0" not in key


def f32(value):
    return struct.unpack("<f", struct.pack("<f", value))[0]


def valid_number(x):
    return type(x) in (float, int) and math.isfinite(x)


def read_weights(path):
    if path is None:
        return (1.0,) * 23
    data = read_json(path, 8192)
    require(isinstance(data, list) and len(data) == 23 and
            all(valid_number(x) and x >= 0 for x in data) and any(data),
            "invalid_static_weight_array")
    weights = tuple(f32(x) for x in data)
    require(all(math.isfinite(x) for x in weights) and any(weights),
            "invalid_float32_weights")
    return weights


def read_json(path, bound):
    with path.open("rb") as stream:
        raw = stream.read(bound + 1)
    require(len(raw) <= bound, "json_input_exceeds_bound")
    return json.loads(raw.decode("utf-8-sig"))


def frozen_path(path):
    path = path.resolve(strict=True)
    require(path.is_file(), "not_a_regular_file")
    # Require a standalone, quiescent snapshot, not an active WAL database.
    for suffix in ("-wal", "-shm", "-journal"):
        require(not Path(str(path) + suffix).exists(),
                "sqlite_companion_present_" + suffix[1:])
    return path


def file_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.digest()


def readonly(path):
    conn = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
    conn.execute("PRAGMA query_only=ON")
    return conn


def load_bliss(path, weights):
    """Snapshot exact keys, including unavailable rows; never fuzzy join.

    Static weighting follows the pinned mixer: adjusted coordinates are f32.
    Distance below accumulates in Python f64, not bit-identical KD-tree f32.
    """
    eligible = set()
    seen = set()
    ignored = set()
    vectors = {}
    counts = Counter()
    with closing(readonly(path)) as conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(TracksV2)")}
        require({"File", "Ignore", *BLISS_COLUMNS} <= columns,
                "bliss_tracksv2_required_columns_missing")
        names = ", ".join(f'"{c}"' for c in BLISS_COLUMNS)
        for key, ignore, *raw in conn.execute(f'SELECT File, Ignore, {names} FROM TracksV2'):
            require(exact_key(key), "bliss_invalid_exact_key")
            require(key not in seen, "bliss_duplicate_exact_key")
            require(len(seen) < MAX_KEYS, "bliss_catalog_exceeds_bound")
            seen.add(key)
            if ignore == 1:
                ignored.add(key)
                counts["ignored"] += 1
                continue
            eligible.add(key)
            if not all(valid_number(x) for x in raw):
                counts["invalid_bliss_vector"] += 1
                continue
            try:
                adjusted = tuple(f32(f32(x) * w) for x, w in zip(raw, weights))
            except (OverflowError, struct.error):
                counts["invalid_bliss_vector"] += 1
                continue
            if not all(math.isfinite(x) for x in adjusted):
                counts["invalid_bliss_vector"] += 1
                continue
            vectors[key] = adjusted
    return eligible, ignored, vectors, counts


def eligible_keys(manifest, eligible, ignored):
    if manifest is None:
        keys = sorted(eligible)
        mode = "all_nonignored_bliss_catalog_keys_proxy"
    else:
        keys = read_json(manifest, MAX_INPUT)
        require(isinstance(keys, list) and 2 <= len(keys) <= MAX_KEYS and
                all(exact_key(k) for k in keys) and len(set(keys)) == len(keys),
                "invalid_or_duplicate_eligible_manifest_keys")
        require(not (set(keys) & ignored),
                "eligible_manifest_contains_ignored_bliss_keys")
        keys = sorted(keys)
        mode = "caller_supplied_independent_eligible_manifest"
    require(2 <= len(keys) <= MAX_KEYS, "eligible_universe_size_out_of_range")
    return keys, mode


def frozen_cohort(tracks, plan, ignored):
    """Derive eligibility from the verified original R6 manifest, not from features."""
    with tracks.open("rb") as stream:
        raw = stream.read(MAX_INPUT + 1)
    require(len(raw) <= MAX_INPUT, "original_manifest_exceeds_bound")
    metadata = read_json(plan, MAX_INPUT)
    require(isinstance(metadata, dict), "invalid_original_plan")
    require(hashlib.sha256(raw).hexdigest() == metadata.get("manifest_sha256"),
            "original_manifest_hash_mismatch")
    keys = raw.decode("utf-8").split("\n")
    if keys[-1] == "":
        keys.pop()
    require(len(keys) == 240 and all(exact_key(k) for k in keys) and
            len(set(keys)) == 240, "invalid_original_240_track_cohort")
    admitted = sorted(k for k in keys if k not in ignored)
    require(len(admitted) >= 2, "insufficient_nonignored_cohort")
    return admitted, {"original_count": len(keys), "excluded_bliss_ignore": len(keys)-len(admitted),
                      "eligible_count": len(admitted), "original_sha256_verified": True}


def resolve_models(path, explicit, experimental):
    with closing(readonly(path)) as conn:
        require(conn.execute("PRAGMA user_version").fetchone()[0] == 3,
                "essentia_schema_not_v3")
        result = {}
        for head in HEADS:
            rows = conn.execute(
                """SELECT DISTINCT t.model_key, m.validated_against_essentia
                   FROM feature_tracks t JOIN feature_models m ON m.model_key=t.model_key
                   WHERE t.model_id=? COLLATE BINARY""", (head,)
            ).fetchall()
            if explicit.get(head) is not None:
                rows = [r for r in rows if r[0] == explicit[head]]
            require(bool(rows), f"{head}_model_key_not_found")
            require(len(rows) == 1, f"{head}_multiple_model_keys_select_explicitly")
            require(exact_key(rows[0][0]) and rows[0][1] in (0, 1),
                    f"{head}_invalid_model_metadata")
            require(rows[0][1] == 1 or experimental,
                    f"{head}_experimental_preview_opt_in_required")
            result[head] = rows[0][0], bool(rows[0][1])
        return result


def choose_seeds(keys, count, seed):
    require(1 <= count <= min(32, len(keys)), "seed_count_exceeds_universe")
    # Hash ordering is independent of database order, feature values and
    # coverage; unavailable seeds stay in the denominator.
    return heapq.nsmallest(
        count, keys,
        key=lambda k: (hashlib.sha256(str(seed).encode("ascii") + b"\0" +
                                       k.encode("utf-8")).digest(), k)
    )


def bliss_search(anchor, candidates, vectors, k, private_scores=None):
    start = time.perf_counter()
    a = vectors.get(anchor)
    if a is None:
        return [], 0, "anchor_unavailable", (time.perf_counter() - start) * 1000
    count = 0

    def distances():
        nonlocal count
        for ordinal, key in enumerate(candidates):
            b = vectors.get(key)
            if b is None:
                continue
            distance = sum((x-y)**2 for x, y in zip(a, b))
            count += 1
            if private_scores is not None:
                private_scores[ordinal] = -distance
            yield distance, ordinal

    result = heapq.nsmallest(k, distances())
    return [ordinal for _, ordinal in result], count, "available", (time.perf_counter() - start) * 1000


def validate_retrieval(doc, n, k, head, model, metric, private_scores=None):
    require(isinstance(doc, dict) and
            doc.get("schema") == "essentia-exact-eligible-retrieval-result-v1" and
            doc.get("eligible_count") == n and doc.get("requested_top_k") == k and
            doc.get("model_id") == head and doc.get("expected_model_key") == model and
            doc.get("metric") == metric and doc.get("production_metric_selected") is False and
            doc.get("playlist_or_queue_mutated") is False, "native_result_envelope_mismatch")
    scored = doc.get("scored_count")
    require(type(scored) is int and 0 <= scored <= n, "native_invalid_scored_count")
    missing = doc.get("unavailable_counts")
    require(isinstance(missing, dict) and all(type(v) is int and v >= 0 for v in missing.values())
            and sum(missing.values()) + scored == n, "native_coverage_accounting_mismatch")
    allowed_reasons = {
        "anchor_unavailable", "requested_head_missing", "feature_row_missing",
        "invalid_feature_row", "reference_validation_missing", "unexpected_feature_status",
        "feature_model_fingerprint_mismatch", "feature_vector_not_available",
        "class_label_order_mismatch", "invalid_feature_vector", "degenerate_vector",
        "invalid_retrieval_score",
    }
    # Geometry error codes may evolve. Do not copy arbitrary child keys into
    # aggregate output; report only reviewed reasons plus a generic remainder.
    safe_missing = Counter()
    for reason, value in missing.items():
        safe_missing[reason if reason in allowed_reasons else "other_unavailable"] += value
    items = doc.get("results")
    require(isinstance(items, list) and len(items) == min(scored, k),
            "native_result_count_mismatch")
    seen = set()
    ordered = []
    previous = None
    for row in items:
        require(isinstance(row, dict), "native_invalid_result_row")
        ordinal, score = row.get("eligible_ordinal"), row.get("score")
        require(type(ordinal) is int and 0 <= ordinal < n and ordinal not in seen
                and valid_number(score) and 0 <= score <= 1,
                "native_invalid_result_ordinal_or_score")
        pair = (-score, ordinal)
        require(previous is None or pair >= previous, "native_result_order_mismatch")
        previous = pair
        seen.add(ordinal)
        ordered.append(ordinal)
        if private_scores is not None:
            private_scores[ordinal] = score
    status = doc.get("anchor_status")
    require(isinstance(status, str) and (status in ("validated", "experimental") or scored == 0),
            "native_anchor_status_mismatch")
    elapsed = doc.get("elapsed_millis")
    require(valid_number(elapsed) and elapsed >= 0, "native_invalid_elapsed_time")
    return ordered, scored, status if status in ("validated", "experimental") else "unavailable", elapsed, dict(safe_missing)


def native_search(binary, feature_db, anchor, candidates, head, model, metric,
                  k, experimental, scratch, timeout, private_scores=None):
    request = {
        "schema": "essentia-exact-eligible-retrieval-v1", "mode": "offline_research",
        "private_retrieval_opt_in": True, "experimental_preview_opt_in": experimental,
        "feature_database": str(feature_db), "anchor_track_file": anchor,
        "model_id": head, "expected_model_key": model, "metric": metric,
        "top_k": k, "eligible_track_files": candidates,
    }
    payload = json.dumps(request, ensure_ascii=False).encode("utf-8")
    require(len(payload) <= MAX_INPUT, "native_request_exceeds_bound")
    with tempfile.TemporaryDirectory(prefix="query-", dir=scratch) as temp:
        req, out = Path(temp) / "request.json", Path(temp) / "result.json"
        with req.open("xb") as stream:
            stream.write(payload)
        start = time.perf_counter()
        proc = subprocess.run(
            [str(binary), "--request", str(req), "--private-report", str(out)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE, timeout=timeout, check=False,
        )
        wall = (time.perf_counter() - start) * 1000
        if proc.returncode != 0:
            # Never forward arbitrary child stderr, even on failure.
            safe_native_codes = {
                "unsupported_retrieval_request", "invalid_retrieval_identity",
                "duplicate_or_invalid_eligible_key", "unsupported_top_k",
                "read_only_retrieval_snapshot_failed",
                "incomplete_or_misaligned_retrieval_snapshot",
                "retrieval_request_unreadable", "invalid_bounded_local_paths",
                "invalid_retrieval_request", "report_serialization_failed",
                "private_report_create_failed", "private_report_write_failed",
            }
            line = proc.stderr.decode("utf-8", errors="replace").strip()
            code = line.removeprefix("Offline retrieval refused: ")
            raise BenchmarkRefusal(code if code in safe_native_codes
                                   else "native_process_failed")
        require(out.is_file(), "native_report_missing")
        parsed = validate_retrieval(read_json(out, 256 * 1024), len(candidates),
                                    k, head, model, metric, private_scores)
        return (*parsed, wall)


def overlap(a, b, k):
    # Fixed K, no changing denominator for partially covered top lists.
    if len(a) < k or len(b) < k:
        return None
    common = len(set(a[:k]) & set(b[:k]))
    return {"overlap": common, "left_only": k-common, "right_only": k-common}


def pool_recall(bliss, target, k, depth, universe_size):
    # Depths beyond the eligible universe or insufficient scored Bliss
    # candidates are explicitly unavailable; never silently clamp.
    if depth > universe_size or len(bliss) < depth or len(target) < k:
        return None
    return len(set(bliss[:depth]) & set(target[:k]))


def summarize_pool_recall(rows, depths, k):
    return [
        {"method": method, "bliss_pool_size": depth, "essentia_top_k": k,
         "comparable_queries": len(values),
         "unavailable_queries": len(rows)-len(values),
         "recovered_count": stats(values),
         "recall_fraction": stats([v/k for v in values]),
         "outside_pool_count": stats([k-v for v in values])}
        for method in METHODS[1:] for depth in depths
        for values in [[r[(method, depth)] for r in rows if r[(method, depth)] is not None]]
    ]


def stats(values):
    if not values:
        return None
    return {"count": len(values), "min": min(values),
            "median": statistics.median(values), "max": max(values),
            "mean": statistics.mean(values)}


def summarize_queries(queries, pairs, k):
    methods = {}
    for method in METHODS:
        rows = [q[method] for q in queries]
        methods[method] = {
            "seed_queries": len(rows),
            "anchor_unavailable_queries": sum(r["anchor_status"] in
                                                ("unavailable", "anchor_unavailable") for r in rows),
            "full_k_queries": sum(r["returned"] == k for r in rows),
            "scored_count": stats([r["scored"] for r in rows]),
            "coverage": stats([r["coverage"] for r in rows]),
            "geometry_or_retrieval_ms": stats([r["internal_ms"] for r in rows]),
            "fresh_process_wall_ms": stats([r["wall_ms"] for r in rows if r["wall_ms"] is not None]),
            "unavailable_counts_total": dict(sum((Counter(r["unavailable"]) for r in rows), Counter())),
        }
    comparisons = []
    for left, right in itertools.combinations(METHODS, 2):
        values = [p[(left, right)] for p in pairs if p[(left, right)] is not None]
        comparisons.append({
            "left": left, "right": right, "requested_k": k,
            "comparable_queries": len(values), "unavailable_queries": len(queries)-len(values),
            "overlap_count": stats([v["overlap"] for v in values]),
            "left_only_count": stats([v["left_only"] for v in values]),
            "right_only_count": stats([v["right_only"] for v in values]),
        })
    return methods, comparisons


def complete_scores(scores, n):
    return len(scores) == n and set(scores) == set(range(n)) and all(
        valid_number(v) for v in scores.values())


def midranks(scores):
    """Ascending, tie-averaged ranks; larger means more similar."""
    order = sorted(scores, key=lambda i: (scores[i], i))
    ranks = {}
    start = 0
    while start < len(order):
        stop = start + 1
        while stop < len(order) and scores[order[stop]] == scores[order[start]]:
            stop += 1
        rank = (start + 1 + stop) / 2
        for i in order[start:stop]:
            ranks[i] = rank
        start = stop
    return ranks


def pearson(x, y):
    if len(x) != len(y) or len(x) < 2:
        return None
    mx, my = statistics.mean(x), statistics.mean(y)
    dx, dy = [v-mx for v in x], [v-my for v in y]
    xx, yy = math.fsum(v*v for v in dx), math.fsum(v*v for v in dy)
    if xx == 0 or yy == 0:
        return None
    r = math.fsum(a*b for a, b in zip(dx, dy)) / math.sqrt(xx*yy)
    return max(-1.0, min(1.0, r))


def full_ranking_agreement(left, right, n):
    if not complete_scores(left, n) or not complete_scores(right, n):
        return None
    a, b = midranks(left), midranks(right)
    return pearson([a[i] for i in range(n)], [b[i] for i in range(n)])


def normalized_scores(scores, n, kind):
    if n < 2 or not complete_scores(scores, n):
        return None
    lo, hi = min(scores.values()), max(scores.values())
    if lo == hi:
        return None
    if kind == "midrank":
        return {i: (v-1)/(n-1) for i, v in midranks(scores).items()}
    if kind == "minmax":
        return {i: (v-lo)/(hi-lo) for i, v in scores.items()}
    raise BenchmarkRefusal("unknown_fusion_normalization")


def fusion_scores(sources, n, kind, components):
    normalized = [(normalized_scores(sources[method], n, kind), weight)
                  for method, weight in components]
    if any(v is None for v, _ in normalized):
        return None
    return {i: math.fsum(v[i]*w for v, w in normalized) for i in range(n)}


def analyze_full_rankings(sources, n, k):
    correlations = {(a, b): full_ranking_agreement(sources[a], sources[b], n)
                    for a, b in itertools.combinations(METHODS, 2)}
    fused = {}
    for method, (kind, components) in FUSIONS.items():
        scores = fusion_scores(sources, n, kind, components)
        if scores is None:
            fused[method] = None
            continue
        top = sorted(scores, key=lambda i: (-scores[i], i))[:k]
        # Compare only when the reference scores cover the entire same pool.
        fused[method] = {
            "overlaps": {
                ref: overlap(top, sorted(sources[ref],
                                          key=lambda i: (-sources[ref][i], i)), k)["overlap"]
                if complete_scores(sources[ref], n) else None
                for ref in METHODS
            },
            "distinct_scores": len(set(scores.values())),
        }
    return correlations, fused


def score_order(scores):
    return sorted(scores, key=lambda i: (-scores[i], i))


def interleaved_pool(rankings, schedule, budget):
    """Fixed successful-admission schedule, refill duplicate draws from same source."""
    positions = dict.fromkeys(schedule, 0)
    admissions = Counter()
    seen = set()
    pool = []
    skipped = 0
    while len(pool) < budget:
        source = schedule[len(pool) % len(schedule)]
        ranking = rankings[source]
        while positions[source] < len(ranking):
            item = ranking[positions[source]]
            positions[source] += 1
            if item in seen:
                skipped += 1
                continue
            seen.add(item)
            pool.append(item)
            admissions[source] += 1
            break
        else:
            # No silent change in source quotas or reduced candidate budget.
            return None
    return {"pool": pool, "duplicate_draws": skipped,
            "source_admissions": dict(admissions), "source_draws": positions}


def analyze_candidate_budgets(sources, n, k, budgets):
    # Compare ALL strategies on the same matched query set. Incomplete or
    # constant source scores invalidate the query rather than favoring a method.
    if any(normalized_scores(sources[m], n, "midrank") is None
           for m in (BLISS, G_CC, M_CC)):
        return None
    rankings = {m: score_order(sources[m]) for m in (BLISS, G_CC, M_CC)}
    targets = {m: set(r[:k]) for m, r in rankings.items()}
    for name, (kind, components) in FUSIONS.items():
        scores = fusion_scores(sources, n, kind, components)
        targets[name] = (set(score_order(scores)[:k])
                         if scores is not None and len(set(scores.values())) > 1 else None)
    result = {}
    for budget in budgets:
        if budget > n:
            continue
        pools = {name: interleaved_pool(rankings, schedule, budget)
                 for name, schedule in POOL_SCHEDULES.items()}
        if any(p is None for p in pools.values()):
            continue
        for name, pool in pools.items():
            admitted = set(pool["pool"])
            result[(budget, name)] = {
                "duplicate_draws": pool["duplicate_draws"],
                "source_admissions": pool["source_admissions"],
                "source_draws": pool["source_draws"],
                "recovery": {t: len(admitted & keys) if keys is not None else None
                             for t, keys in targets.items()},
            }
    return result


def summarize_candidate_budgets(rows, budgets, k, n):
    """Only aggregate counts; preserve matched denominators and paired deltas."""
    result = []
    for budget in budgets:
        matched = [r for r in rows if r is not None and
                   all((budget, name) in r for name in POOL_SCHEDULES)]
        strategies = []
        for name, schedule in POOL_SCHEDULES.items():
            values = [r[(budget, name)] for r in matched]
            targets = []
            for target in POOL_TARGETS:
                paired = [(r[(budget, name)]["recovery"][target],
                           r[(budget, "bliss_only_v1")]["recovery"][target])
                          for r in matched
                          if r[(budget, name)]["recovery"][target] is not None]
                recovered = [a for a, _ in paired]
                targets.append({
                    "target": target, "comparable_queries": len(paired),
                    "unavailable_queries": len(rows)-len(paired),
                    "recovered_count": stats(recovered),
                    "recall_fraction": stats([v/k for v in recovered]),
                    "paired_delta_vs_bliss_count": stats([a-b for a, b in paired]),
                })
            strategies.append({
                "strategy": name, "schedule": list(schedule),
                "admitted_unique_count": budget if matched else None,
                "duplicate_draws": stats([v["duplicate_draws"] for v in values]),
                "source_admissions": {m: stats([v["source_admissions"].get(m, 0)
                                                for v in values])
                                      for m in dict.fromkeys(schedule)},
                "source_draws": {m: stats([v["source_draws"][m] for v in values])
                                 for m in dict.fromkeys(schedule)},
                "targets": targets,
            })
        result.append({"candidate_budget": budget,
                       "matched_queries": len(matched),
                       "unavailable_queries": len(rows)-len(matched),
                       "strategies": strategies})
    return {
        "candidate_count_per_seed": n, "target_top_k": k,
        "query_count": len(rows),
        "status": "DESCRIPTIVE_MATCHED_BUDGET_NOT_HUMAN_RELEVANCE_OR_SPEED",
        "scope": "all_three_source_scores_complete_and_nonconstant",
        "admission_policy": "fixed_schedule_unique_admissions_same_source_duplicate_refill",
        "source_priority": "fixed_schedule_start_not_rotated",
        "target_scope": "frozen_full_universe_rankings_not_recomputed_in_pool",
        "budgets": result,
    }


def summarize_full_rankings(rows, k, n):
    correlations = []
    for a, b in itertools.combinations(METHODS, 2):
        values = [r[0][(a, b)] for r in rows if r[0][(a, b)] is not None]
        correlations.append({
            "left": a, "right": b,
            "comparable_queries": len(values),
            "unavailable_queries": len(rows)-len(values),
            "spearman": stats(values),
        })
    fusions = []
    for method, (kind, components) in FUSIONS.items():
        valid = [r[1][method] for r in rows if r[1][method] is not None]
        comparisons = []
        for ref in METHODS:
            values = [r["overlaps"][ref] for r in valid if r["overlaps"][ref] is not None]
            comparisons.append({
                "reference": ref, "comparable_queries": len(values),
                "unavailable_queries": len(rows)-len(values),
                "overlap_count": stats(values),
                "fusion_only_count": stats([k-v for v in values]),
            })
        fusions.append({
            "method": method, "normalization": kind,
            "weights": dict(components), "available_queries": len(valid),
            "unavailable_queries": len(rows)-len(valid),
            "distinct_fused_scores": stats([r["distinct_scores"] for r in valid]),
            "comparisons": comparisons,
        })
    return {
        "candidate_count_per_seed": n, "top_k": k,
        "query_count": len(rows),
        "scope": "complete_identical_candidate_sets_only",
        "rank_ties": "average_ranks_exact_score_equality",
        "constant_or_incomplete_correlation_inputs": "unavailable",
        "fusion_input_policy": "complete_nonconstant_inputs_required_no_weight_redistribution",
        "fusion_tie_break": "ascending_exact_key_ordinal",
        "normalization_scope": "per_query_not_globally_calibrated_pair_scores",
        "correlations": correlations, "fusions": fusions,
    }


def peak_memory():
    """Runner lifetime peak RSS only; never mislabel as engine peak memory."""
    if sys.platform == "win32":
        try:
            import ctypes as c
            from ctypes import wintypes as w

            class Counters(c.Structure):
                _fields_ = [("cb", w.DWORD), ("faults", w.DWORD)] + [
                    (name, c.c_size_t) for name in (
                        "peak_ws", "ws", "peak_paged", "paged",
                        "peak_nonpaged", "nonpaged", "pagefile", "peak_pagefile")
                ]

            get_current = c.WinDLL("kernel32").GetCurrentProcess
            get_current.restype = w.HANDLE
            fn = c.WinDLL("psapi").GetProcessMemoryInfo
            fn.argtypes = [w.HANDLE, c.POINTER(Counters), w.DWORD]
            fn.restype = w.BOOL
            counters = Counters()
            counters.cb = c.sizeof(counters)
            if fn(get_current(), c.byref(counters), counters.cb):
                return int(counters.peak_ws)
        except (OSError, AttributeError):
            pass
    elif sys.platform.startswith("linux") or sys.platform == "darwin":
        import resource
        value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(value * (1024 if sys.platform.startswith("linux") else 1))
    return None


def benchmark(args):
    require(1 <= args.top_k <= 1000 and 1 <= args.seeds <= 32 and 1 <= args.timeout <= 1800,
            "benchmark_parameters_out_of_range")
    bliss = checked("bliss_snapshot", frozen_path, args.bliss_db)
    features = checked("essentia_snapshot", frozen_path, args.feature_db)
    require(bliss != features, "same_source_database")
    binary = checked("retrieval_binary", args.retrieval_binary.resolve, True)
    require(binary.is_file(), "retrieval_binary_not_a_file")
    output = args.output.resolve()
    require(output.parent.is_dir() and not output.exists(), "output_path_unavailable_or_exists")
    require(output != bliss and output != features, "output_matches_source")
    source_hashes = (checked("bliss_digest", file_digest, bliss),
                     checked("essentia_digest", file_digest, features))
    weights = checked("weights", read_weights, args.weights)
    start = time.perf_counter()
    available, ignored, vectors, bliss_counts = checked("bliss_catalog", load_bliss, bliss, weights)
    load_ms = (time.perf_counter() - start) * 1000
    original_tracks = getattr(args, "original_tracks", None)
    original_plan = getattr(args, "original_plan", None)
    require(bool(original_tracks) == bool(original_plan), "original_tracks_and_plan_required_together")
    require(not (original_tracks and args.eligible_manifest), "conflicting_eligibility_inputs")
    cohort = None
    if original_tracks:
        keys, cohort = checked("original_cohort", frozen_cohort, original_tracks, original_plan, ignored)
        universe_mode = "verified_original_240_track_cohort_minus_bliss_ignored"
    else:
        keys, universe_mode = checked("eligibility", eligible_keys, args.eligible_manifest, available, ignored)
    depths = sorted(set(getattr(args, "bliss_pool_sizes", None) or []))
    require(all(type(d) is int and args.top_k <= d <= 250000 for d in depths),
            "invalid_bliss_pool_sizes")
    require(args.top_k < len(keys), "top_k_exceeds_candidate_pool")
    budgets = sorted(set(getattr(args, "hybrid_budgets", None) or []))
    require(all(type(b) is int and args.top_k <= b <= 1000 for b in budgets),
            "invalid_hybrid_budgets")
    full = getattr(args, "full_ranking_fusion", False)
    require(not budgets or full, "hybrid_budgets_require_full_ranking_fusion")
    require(not full or 2 <= len(keys)-1 <= 1000,
            "full_ranking_fusion_requires_2_to_1000_candidates")
    models = checked("essentia_models", resolve_models, features,
                     {"genre": args.genre_model_key, "moodtheme": args.moodtheme_model_key},
                     args.experimental_preview_opt_in)
    seeds = choose_seeds(keys, args.seeds, args.seed)
    queries, pairs, recall_rows, full_rows, budget_rows = [], [], [], [], []
    with tempfile.TemporaryDirectory(prefix="essentia-engine-benchmark-", dir=output.parent) as scratch:
        for seed_index, anchor in enumerate(seeds, 1):
            candidates = [k for k in keys if k != anchor]
            n = len(candidates)
            ranks = {}
            rows = {}
            scores = {m: {} for m in METHODS} if full else {}
            bliss_depth = n if full else min(n, max([args.top_k] + depths))
            bliss_pool, count, status, ms = bliss_search(
                anchor, candidates, vectors, bliss_depth, scores.get(BLISS))
            top = bliss_pool[:args.top_k]
            ranks[BLISS] = top
            rows[BLISS] = {"returned": len(top), "scored": count, "coverage": count/n,
                           "anchor_status": status, "internal_ms": ms, "wall_ms": None,
                           "unavailable": {"bliss_unavailable": n-count}}
            for head in HEADS:
                for metric in METRICS:
                    method = f"{head}:{metric}"
                    top, count, status, ms, missing, wall = checked(
                        f"seed_{seed_index}:{method}", native_search,
                        binary, features, anchor, candidates, head, models[head][0], metric,
                        n if full else args.top_k, args.experimental_preview_opt_in,
                        scratch, args.timeout, scores.get(method))
                    top = top[:args.top_k]
                    ranks[method] = top
                    rows[method] = {"returned": len(top), "scored": count, "coverage": count/n,
                                    "anchor_status": status, "internal_ms": ms, "wall_ms": wall,
                                    "unavailable": missing}
            if full:
                full_rows.append(analyze_full_rankings(scores, n, args.top_k))
            if budgets:
                budget_rows.append(analyze_candidate_budgets(scores, n, args.top_k, budgets))
            if depths:
                recall_rows.append({
                    (method, depth): pool_recall(bliss_pool, ranks[method], args.top_k, depth, n)
                    for method in METHODS[1:] for depth in depths
                })
            queries.append(rows)
            pairs.append({(a, b): overlap(ranks[a], ranks[b], args.top_k)
                          for a, b in itertools.combinations(METHODS, 2)})
    # End-of-run hash plus journal checks detect many accidental changes.
    # This is not a concurrency lock or proof of cross-database audio identity.
    checked("bliss_snapshot_final", frozen_path, bliss)
    checked("essentia_snapshot_final", frozen_path, features)
    require(source_hashes == (file_digest(bliss), file_digest(features)),
            "source_database_changed_during_run")
    methods, comparisons = summarize_queries(queries, pairs, args.top_k)
    return {
        "schema": "essentia-bliss-independent-retrieval-benchmark-v1",
        "status": "EXPLORATORY_RETRIEVAL_NOT_MUSICAL_QUALITY_OR_PRODUCTION_SPEED",
        "universe": {"mode": universe_mode, "keys": len(keys),
                     "bliss_catalog_nonignored": len(available),
                     "bliss_catalog_ignored": bliss_counts["ignored"],
                     "eligible_valid_bliss_vectors": sum(k in vectors for k in keys),
                     "eligible_keys_absent_from_nonignored_bliss_catalog": sum(k not in available for k in keys),
                     "live_host_eligibility_verified": False},
        "seed_selection": {"method": "sha256_seed_and_exact_key_order_before_scoring",
                           "seed": args.seed, "queries": len(seeds)},
        "top_k": args.top_k, "static_weights": list(weights),
        "model_reference_validated": {h: models[h][1] for h in HEADS},
        "experimental_preview_opt_in": args.experimental_preview_opt_in,
        "methods": methods, "comparisons": comparisons,
        "original_cohort_preparation": cohort,
        "candidate_pool_recall": summarize_pool_recall(recall_rows, depths, args.top_k),
        "full_ranking_fusion": summarize_full_rankings(full_rows, args.top_k, len(keys)-1)
        if full else None,
        "hybrid_candidate_budgets": summarize_candidate_budgets(
            budget_rows, budgets, args.top_k, len(keys)-1) if budgets else None,
        "timing": {"bliss_snapshot_load_ms": load_ms,
                   "bliss_geometry": "python_float64_exhaustive_scan_preloaded_f32_weighted_coordinates",
                   "essentia": "rust_fresh_process_read_only_lookup_decode_score_and_top_k",
                   "os_cache_controlled": False, "production_speed_comparison_valid": False,
                   "runner_peak_resident_bytes": peak_memory(), "per_engine_peak_memory_bytes": None},
        "source_database_hashes_unchanged": True, "audio_byte_identity_verified": False,
        "production_metric_selected": False, "playlist_or_queue_mutated": False,
    }


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("bliss-db", "feature-db", "retrieval-binary", "output"):
        p.add_argument("--"+name, type=Path, required=True)
    p.add_argument("--eligible-manifest", type=Path)
    p.add_argument("--original-tracks", type=Path)
    p.add_argument("--original-plan", type=Path)
    p.add_argument("--bliss-pool-sizes", nargs="+", type=int,
                   help="Optional Bliss shortlist depths; no automatic clamping of results")
    p.add_argument("--full-ranking-fusion", action="store_true",
                   help="Opt-in complete score rankings and fixed fusion, at most 1000 candidates")
    p.add_argument("--hybrid-budgets", nargs="+", type=int,
                   help="Matched unique candidate budgets; requires --full-ranking-fusion")
    p.add_argument("--weights", type=Path)
    p.add_argument("--genre-model-key")
    p.add_argument("--moodtheme-model-key")
    p.add_argument("--seeds", type=int, default=3)
    p.add_argument("--seed", type=int, default=20261210)
    p.add_argument("--top-k", type=int, default=50)
    p.add_argument("--timeout", type=int, default=180)
    p.add_argument("--experimental-preview-opt-in", action="store_true")
    return p


def main():
    args = parser().parse_args()
    try:
        report = benchmark(args)
        payload = json.dumps(report, indent=2, allow_nan=False) + "\n"
        fd = os.open(args.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            out.write(payload)
        print(payload, end="")
    except BenchmarkRefusal as exc:
        print(f"Benchmark refused: {exc}", file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError, sqlite3.Error, OverflowError,
            struct.error, subprocess.SubprocessError) as exc:
        print(f"Benchmark refused: unclassified_stage: {type(exc).__name__}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
