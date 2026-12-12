# Composite/contextual exact retrieval experiment

Experimental executable essentia-composite-retrieval connects MetricPlan and
the consolidated pinned reader to ExactTopK. The existing single-head CLI and
Guidance geometry APIs are unchanged. No Lyrion, Bliss database, scanner,
network, learning or selected production metric. The caller supplies an
explicit eligible universe and ordered anchor occurrences (repetitions
preserved). Each enabled head has an exact model pin, fixed weight in (0,1],
and a versioned geometry. Absent head config disables that head. Labels are
bound from the first valid pinned anchor and checked by MetricPlan. All
required heads and anchors must be eligible; no candidate-dependent
renormalization. Current rows only, experimental preview explicit.
The caller owns identity/source eligibility and must provide a completed
closed immutable database, never a live scanner DB. Explicit closed opt-in
and no SQLite companions before/after are sanity checks, not a lease,
cryptographic source attestation or proof of no concurrent writer.

Private request JSON example (replace illustrative paths and exact pins):
```json
{
  "schema": "essentia-composite-retrieval-v1",
  "mode": "offline_research",
  "private_retrieval_opt_in": true,
  "closed_snapshot_opt_in": true,
  "experimental_preview_opt_in": true,
  "feature_database": "/private/completed/features.sqlite",
  "anchor_track_files": ["a.flac", "b.flac", "a.flac"],
  "heads": {
    "genre": {"expected_model_key": "exact-genre-key", "metric": "affine_centered_cosine_v1", "weight": 0.75},
    "moodtheme": {"expected_model_key": "exact-mood-key", "metric": "weighted_jaccard_v1", "weight": 0.25}
  },
  "top_k": 20,
  "eligible_track_files": ["c.flac", "d.flac"]
}
```

cargo run --release -p essentia-similarity-shadow --bin essentia-composite-retrieval -- --request /private/request.json --private-report /private/new-report.json

Report is private and create-new, contains ordinal/cost only, aggregate
coverage and reason counts, metric config and timing. Required anchor
failure is explicit nonzero exit, no report; unavailable candidates are
counted once by first failed required head (not a per-head audit).
1–32 anchor occurrences; 1–250000 unique eligible keys disjoint from
anchors; 1–1000 results; 64MiB request bound. 256 rows per read batch, one
read transaction, O(K) heap; work scales with eligible candidates ×
anchors × enabled feature dimensions (some geometries sort label ranks).
Input identity list itself is retained. TopK uses 1-cost as ranking proxy,
reports 1-score; ties after floating point conversion use original ordinal.
Mean of pair costs is order-insensitive except rounding, not a directional
transition model. No claim of route calibration or full-scale performance.

CI uses actual pinned analyser main DDL and 600 synthetic eligible keys
over three batches. Independent Python centered cosine / weighted Jaccard
reference verifies complete score coverage and sorted costs, prefix top-K,
single anchor and repeated anchors; rejects missing/invalid/mixed heads,
missing anchors, absent preview and snapshot consent, companion file and
seed eligibility. Source digest unchanged; output no private track names.
This qualifies computation, not musical utility, source freshness,
production provenance or final engine interface. No new listening labels
or full-library scan. Weight values in examples are illustrative only.
