# Internal experimental metric architecture

Versioned fixed-weight composition and mean pair-cost context are research
baselines only. No transport, plugin discovery, production calibration,
model training or choice of General Metric. Keep existing Metric enum,
ProfileMetric parser and shadow/retrieval CLI unchanged. The new
essentia-similarity-core::composite module accepts explicitly pinned Genre87
and/or Mood56 heads, each with a fixed exact model_key, ordered labels,
versioned geometry and positive finite weight at most one. A disabled head
is absent, not a zero-weight active head. Caller owns provenance,
validation consent and source eligibility. Costs are weighted means of
1 - existing profile_similarity, normalized once by fixed total weight.
No per-candidate normalization or cross-model calibration. If any required
head, exact pin, labels or valid nondegenerate vector is missing, return
an error; never substitute a zero or silently reweight the surviving head.
Different head subsets are different experiments and not comparable scores.

Explicit mean_pair_cost_v1 averages these costs over 1–32 caller-selected
anchor occurrences, preserving repetitions. It is an order-insensitive
baseline (up to floating-point rounding), not a learned, Adaptive, or
directional continuation model. Single anchor equals pair cost. No route
quality, full-library latency or interface compatibility claim. Retain
mathematical core independent of database and Lyrion, connect to the reader
in later offline experiments. Tests verify geometry composition, fixed
weights, identity/label guards, unavailable data, context mean and
configuration validation.

General and Personal Metric future research: compare existing single-head
baselines and prospectively fixed combinations against independent
reference sets; do not fit to historical 12-item pilot. Preserve separate
aspect labels and held-out track/artist/group splits. A later learned
artifact should bind exact model keys and class order, versioned transforms,
objective, training split/provenance, weights and validation results.
No human ratings or private track IDs in committed artifacts. Consider
regularized nonnegative head weights before higher-dimensional learned
transforms, with held-out comparison to fixed weights and baseline.
Personal learning requires individual consented observations and a separate
test set; absent personal evidence retain explicit general configuration.
No default metric selected. Correlation/teacher transfer and embedding
research remain separate; current store only supports Genre87 and Mood56.
