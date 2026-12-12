#!/usr/bin/env python3
"""Local aggregate-only diagnostics of a frozen private comparison report.

No raw candidate scores, identities, model keys or paths are emitted.
Results are descriptive, not calibrated guidance or musical-quality evidence.
"""
import argparse
import itertools
import json
import math
import statistics
import sys
from pathlib import Path

HEADS = ("genre", "moodtheme")
METRICS = (
    "affine_cosine_v1", "affine_centered_cosine_v1", "affine_rms_v1",
    "weighted_jaccard_v1", "top_label_match_v1", "top6_cutoff_jaccard_v1",
    "top6_ranked_jaccard_v1", "top12_ranked_jaccard_v1",
)
SCHEMA = "essentia-private-profile-comparison-result-v1"
LIMIT = 256 * 1024


def require(condition):
    if not condition:
        raise ValueError("invalid private comparison report")


def integer(x):
    return type(x) is int


def finite_score(x):
    return type(x) in (int, float) and math.isfinite(x) and 0 <= x <= 1


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def read_report(path):
    with Path(path).open("rb") as source:
        data = source.read(LIMIT + 1)
    require(len(data) <= LIMIT)
    return json.loads(data, object_pairs_hook=unique_object)


def midranks(values):
    """Ascending average ranks; ties must not inherit Bliss order."""
    order = sorted(range(len(values)), key=values.__getitem__)
    ranks = [0.0] * len(order)
    i = 0
    while i < len(order):
        j = i + 1
        while j < len(order) and values[order[j]] == values[order[i]]:
            j += 1
        rank = (i + j - 1) / 2
        for index in order[i:j]:
            ranks[index] = rank
        i = j
    return ranks


def spearman(left, right):
    if len(left) < 2 or len(left) != len(right):
        return None
    a, b = midranks(left), midranks(right)
    ma, mb = statistics.mean(a), statistics.mean(b)
    da, db = [x - ma for x in a], [x - mb for x in b]
    denom = math.sqrt(sum(x*x for x in da) * sum(y*y for y in db))
    if denom == 0:
        return None
    return max(-1.0, min(1.0, sum(x*y for x, y in zip(da, db)) / denom))


def distribution(scores):
    ordered = sorted(scores)
    if not ordered:
        return None

    def quantile(p):
        index = (len(ordered) - 1) * p
        lo = int(index)
        hi = min(lo + 1, len(ordered) - 1)
        return ordered[lo] + (ordered[hi] - ordered[lo]) * (index - lo)

    return {
        "min": ordered[0], "p25": quantile(.25),
        "median": quantile(.5), "p75": quantile(.75),
        "max": ordered[-1], "mean": statistics.mean(ordered),
        "distinct_scores": len(set(ordered)),
    }


def ordered_top(scores, k):
    order = sorted(range(len(scores)), key=lambda i: (-scores[i], i))
    boundary_tie = k < len(order) and scores[order[k-1]] == scores[order[k]]
    return set(order[:k]), boundary_tie


def validate_report(doc):
    require(isinstance(doc, dict) and doc.get("schema") == SCHEMA)
    require(doc.get("production_metric_selected") is False)
    require(doc.get("playlist_or_queue_mutated") is False)
    require(type(doc.get("experimental_preview_opt_in")) is bool)
    n = doc.get("candidate_count")
    require(integer(n) and 2 <= n <= 50)
    heads = doc.get("heads")
    require(isinstance(heads, list) and len(heads) == 2)
    result = {}
    for head in heads:
        require(isinstance(head, dict))
        model = head.get("model_id")
        require(model in HEADS and model not in result)
        require(isinstance(head.get("expected_model_key"), str) and
                bool(head["expected_model_key"]))
        require(isinstance(head.get("anchor_status"), str))
        metrics = head.get("metrics")
        require(isinstance(metrics, list) and len(metrics) == len(METRICS))
        entries = {}
        for metric in metrics:
            require(isinstance(metric, dict))
            name = metric.get("metric")
            require(name in METRICS and name not in entries)
            candidates = metric.get("candidates")
            require(isinstance(candidates, list) and len(candidates) == n)
            by_rank = {}
            for candidate in candidates:
                require(isinstance(candidate, dict))
                rank = candidate.get("baseline_rank")
                require(integer(rank) and 0 <= rank < n and rank not in by_rank)
                require(all(key in candidate for key in
                            ("score", "shadow_rank", "unavailable_reason")))
                score, shadow, reason = (candidate["score"], candidate["shadow_rank"],
                                         candidate["unavailable_reason"])
                if score is None:
                    require(isinstance(reason, str) and bool(reason) and shadow is None)
                else:
                    require(finite_score(score) and reason is None)
                    require(shadow is None or (integer(shadow) and 0 <= shadow < n))
                by_rank[rank] = (score, shadow)
            scores = [by_rank[i][0] for i in range(n)]
            count = sum(x is not None for x in scores)
            complete = count == n
            require(integer(metric.get("scored_count")) and metric["scored_count"] == count)
            require(metric.get("complete_pool") is complete)
            if complete:
                order = sorted(range(n), key=lambda i: (-scores[i], i))
                require(all(by_rank[i][1] == j for j, i in enumerate(order)))
            else:
                require(all(shadow is None for _, shadow in by_rank.values()))
            entries[name] = scores
        result[model] = entries
    return n, result


def summarize(doc):
    n, validated = validate_report(doc)
    series = {(head, metric): validated[head][metric]
              for head in HEADS for metric in METRICS}
    ks = sorted({min(k, n) for k in (3, 5, 10)})
    summaries = []
    for (head, metric), scores in series.items():
        valid = [s for s in scores if s is not None]
        complete = len(valid) == n
        top = []
        if complete:
            for k in ks:
                selected, tied = ordered_top(scores, k)
                top.append({"k": k, "overlap_count": len(selected & set(range(k))),
                            "boundary_tie": tied})
        summaries.append({
            "head": head, "metric": metric,
            "scored_count": len(valid), "coverage": len(valid) / n,
            "complete_pool": complete, "distribution": distribution(valid),
            # Better scores and earlier Bliss ranks have the same direction.
            # No partial-pool ranking; constant scores return null, not 1.
            "spearman_vs_bliss": spearman([-i for i in range(n)], scores)
            if complete else None,
            "top_k_vs_bliss": top if complete else None,
        })
    pairs = []
    for (a, x), (b, y) in itertools.combinations(series.items(), 2):
        common = sum(u is not None and v is not None for u, v in zip(x, y))
        complete = common == n
        top = []
        if complete:
            for k in ks:
                tx, tie_x = ordered_top(x, k)
                ty, tie_y = ordered_top(y, k)
                top.append({"k": k, "overlap_count": len(tx & ty),
                            "boundary_tie": tie_x or tie_y})
        pairs.append({
            "left": {"head": a[0], "metric": a[1]},
            "right": {"head": b[0], "metric": b[1]},
            "common_scored_count": common, "complete_common_pool": complete,
            "spearman": spearman(x, y) if complete else None,
            "top_k_overlap": top if complete else None,
        })
    return {
        "schema": "essentia-profile-comparison-summary-v1",
        "status": "DESCRIPTIVE_ONLY_NO_QUALITY_OR_CALIBRATION_CLAIM",
        "candidate_count": n,
        "experimental_preview_opt_in": doc["experimental_preview_opt_in"],
        "metrics": summaries, "pairwise": pairs,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    try:
        summary = summarize(read_report(args.report))
        # Aggregates may reveal score extrema for small cohorts. Keep local.
        print(json.dumps(summary, allow_nan=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError, OverflowError):
        print("Comparison summary refused: invalid or unreadable local report",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
