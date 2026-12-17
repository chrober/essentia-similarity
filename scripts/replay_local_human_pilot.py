#!/usr/bin/env python3
"""Replay existing 12-pair human pilot; no inference, fitting or network."""
from __future__ import annotations

import argparse
import csv
import io
import itertools
import json
import math
import os
from pathlib import Path
import sys

import benchmark_independent_engines as bm

RATINGS = ("genre_similarity_1to5", "mood_energy_similarity_1to5",
           "timbre_similarity_1to5", "next_track_suitability_1to5")
FIELDS = ("left", "right", *RATINGS, "confidence_1to3", "notes")
SCORES = ("genre_cosine", "genre_centered_cosine", "mood_cosine",
          "mood_centered_cosine", "embedding_cosine")
G, M, E = "genre_centered_cosine", "mood_centered_cosine", "embedding_cosine"
# Match the historical global_pairwise_fusion.py specification exactly.
FUSIONS = {
    "global_genre_mood_equal": (G, M),
    "global_genre_audio_equal": (G, E),
    "global_mood_audio_equal": (M, E),
    "global_genre_mood_audio_equal": (G, M, E),
}
METHODS = (*SCORES, *FUSIONS, bm.BLISS)
LIMIT = 1024 * 1024


def bounded(path):
    with path.open("rb") as stream:
        raw = stream.read(LIMIT+1)
    bm.require(len(raw) <= LIMIT, "pilot_input_exceeds_bound")
    return raw


def unique_object(items):
    result = {}
    for key, value in items:
        bm.require(key not in result, "duplicate_audit_json_key")
        result[key] = value
    return result


def load_pilot(ratings, audit):
    raw = bounded(ratings)
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        data = raw.decode("utf-16")
    else:
        try:
            data = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            data = raw.decode("cp1252")
    bm.require(bool(data.splitlines()), "empty_ratings")
    header = data.splitlines()[0]
    delimiter = max((",", ";", "\t"), key=header.count)
    reader = csv.DictReader(io.StringIO(data, newline=""), delimiter=delimiter)
    bm.require(tuple(reader.fieldnames or []) == FIELDS, "unexpected_rating_fields")
    reviews = list(reader)
    doc = json.loads(bounded(audit).decode("utf-8-sig"), object_pairs_hook=unique_object)
    bm.require(isinstance(doc, dict) and
               doc.get("schema") == "private_blinded_local_ab_pilot_selection_v1",
               "unexpected_audit_schema")
    pairs = doc.get("pairs_private_do_not_open_before_review")
    bm.require(isinstance(pairs, list) and len(pairs) == len(reviews) == 12,
               "expected_original_12_pairs")
    rows, seen = [], set()
    for i, (review, pair) in enumerate(zip(reviews, pairs), 1):
        bm.require(None not in review and all(v is not None for v in review.values()),
                   "malformed_rating_row")
        a, b = review["left"], review["right"]
        bm.require(bm.exact_key(a) and bm.exact_key(b) and a != b and
                   a not in seen and b not in seen, "invalid_or_repeated_track_key")
        seen.update((a, b))
        bm.require(isinstance(pair, dict) and pair.get("pair_number") == i and
                   pair.get("left") == a and pair.get("right") == b,
                   "audit_rating_identity_order_mismatch")
        scores = pair.get("similarity_scores_not_probabilities")
        bm.require(isinstance(scores, dict) and set(scores) == set(SCORES) and
                   all(bm.valid_number(v) and -1.000001 <= v <= 1.000001
                       for v in scores.values()), "invalid_sealed_scores")
        human = {}
        for field in (*RATINGS, "confidence_1to3"):
            value = review[field].strip()
            upper = 3 if field == "confidence_1to3" else 5
            bm.require(value in {str(n) for n in range(1, upper+1)}, "incomplete_human_rating")
            human[field] = int(value)
        rows.append({"pair": (a, b), "nonmusic": i == 10, "scores": dict(scores),
                     "human": human})
    return rows


def add_fusions_and_bliss(rows, vectors, ignored, eligible):
    reasons = {}
    for row in rows:
        scores = row["scores"]
        for name, parts in FUSIONS.items():
            raw = [scores[p] for p in parts]
            scores[name] = (math.fsum((1+max(-1., min(1., v)))/2 for v in raw)/len(raw)
                            if all(-1.00000001 <= v <= 1.00000001 for v in raw)
                            else None)
        a, b = row["pair"]
        if a in vectors and b in vectors:
            scores[bm.BLISS] = -sum((x-y)**2 for x, y in zip(vectors[a], vectors[b]))
        else:
            scores[bm.BLISS] = None
            reason = ("ignored_key" if a in ignored or b in ignored else
                      "absent_exact_key" if a not in eligible or b not in eligible else
                      "invalid_vector")
            reasons[reason] = reasons.get(reason, 0)+1
    return reasons


def rho(xs, ys):
    if len(xs) < 3:
        return None
    return bm.full_ranking_agreement(dict(enumerate(xs)), dict(enumerate(ys)), len(xs))


def method_summary(rows, method, rating):
    used = [r for r in rows if r["scores"][method] is not None]
    x = [r["scores"][method] for r in used]
    y = [r["human"][rating] for r in used]
    value = rho(x, y)
    loo = [rho(x[:i]+x[i+1:], y[:i]+y[i+1:]) for i in range(len(x))]
    return {"rated_pairs": len(rows), "scored_pairs": len(used),
            "missing_pairs": len(rows)-len(used), "spearman": value,
            "loo_spearman": bm.stats([v for v in loo if v is not None]),
            "loo_unavailable": sum(v is None for v in loo)}


def summarize(rows):
    # All available observations per method, plus a matched cohort across
    # every method. Paired differences only on that explicitly shared subset.
    matched = [r for r in rows if all(r["scores"][m] is not None for m in METHODS)]
    return {"rated_pairs": len(rows), "matched_all_methods_pairs": len(matched),
            "available_by_method": {
                m: {d: method_summary(rows, m, d) for d in RATINGS} for m in METHODS},
            "matched_all_methods": {
                m: {d: method_summary(matched, m, d) for d in RATINGS} for m in METHODS}}


def evaluate(ratings, audit, bliss, output):
    bliss = bm.frozen_path(bliss)
    ratings, audit = ratings.resolve(strict=True), audit.resolve(strict=True)
    inputs = (ratings, audit, bliss)
    output = output.resolve()
    bm.require(len(set(inputs)) == 3 and output not in inputs and
               output.parent.is_dir() and not output.exists(), "unsafe_output_or_input_paths")
    before = tuple(bm.file_digest(p) for p in inputs)
    rows = bm.checked("original_pilot", load_pilot, ratings, audit)
    eligible, ignored, vectors, _ = bm.checked("bliss_snapshot", bm.load_bliss, bliss, (1.,)*23)
    reasons = add_fusions_and_bliss(rows, vectors, ignored, eligible)
    report = {
        "schema": "existing_local_human_pilot_global_fusion_replay_v1",
        "status": "EXPLORATORY_SINGLE_LISTENER_MODEL_SELECTED_NO_INDEPENDENT_VALIDATION",
        "original_rated_pairs": 12, "original_distinct_tracks": 24,
        "music_only_pairs": 11, "bliss_unavailable_pair_reasons": reasons,
        "fusion_contract": "global_pairwise_equal_weight_affine_cosine_v1",
        "fusion_components": FUSIONS, "normalization": "fixed_affine_no_query_scaling",
        "bliss_geometry": "negative_static_squared_euclidean_all_23_weights_one",
        "bliss_audio_identity_or_historical_snapshot_verified": False,
        "source_scores": "original_sealed_pilot_not_new_model_inference",
        "full_12": summarize(rows),
        "music_11": summarize([r for r in rows if not r["nonmusic"]]),
        "source_inputs_unchanged": True, "fit_performed": False,
        "production_metric_selected": False, "playlist_or_queue_mutated": False,
    }
    bm.frozen_path(bliss)
    bm.require(before == tuple(bm.file_digest(p) for p in inputs), "source_input_changed")
    data = json.dumps(report, indent=2, allow_nan=False)+"\n"
    with os.fdopen(os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600),
                   "w", encoding="utf-8") as stream:
        stream.write(data)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ratings", "selection-audit", "bliss-db", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    try:
        report = bm.checked("pilot_replay", evaluate, args.ratings, args.selection_audit,
                            args.bliss_db, args.output)
    except bm.BenchmarkRefusal as exc:
        print("Pilot replay refused: "+str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
