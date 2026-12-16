# Historical research figures

Generated directly from eight checksummed original aggregate JSON reports and the exact tracked R7 result document. This is a new presentation, not the original historical plots. R7 has only documented rounded values; no missing primary data are invented. The retrieval and human pilot data are exploratory; engineering measures do not establish musical quality. Open the full SVG to inspect individual labels.

## Reproduction

Run `node research/history/generate_history_figures.mjs` then `node research/history/generate_history_figures.mjs --check` from repository root with Node.js 22. No additional libraries or local databases are required. The source manifest lists the source of each figure; the generator validates original report hashes and the R7 Git blob. See [evidence chain](EVIDENCE.md) and [missing data](GAPS.md).

## December retrieval

### Independent retrieval — shared Top-20 tracks

![Independent retrieval — shared Top-20 tracks](figures/retrieval-top20-overlap.svg)

[Open SVG](figures/retrieval-top20-overlap.svg) · Source: `data/hybrid-retrieval.json`

### Complete-ranking agreement

![Complete-ranking agreement](figures/retrieval-rank-agreement.svg)

[Open SVG](figures/retrieval-rank-agreement.svg) · Source: `data/hybrid-retrieval.json`

### Bliss-prefix recall — mean

![Bliss-prefix recall — mean](figures/retrieval-pool-recall-mean.svg)

[Open SVG](figures/retrieval-pool-recall-mean.svg) · Source: `data/hybrid-retrieval.json`

### Bliss-prefix recall — min

![Bliss-prefix recall — min](figures/retrieval-pool-recall-min.svg)

[Open SVG](figures/retrieval-pool-recall-min.svg) · Source: `data/hybrid-retrieval.json`

### Bliss-prefix recall — max

![Bliss-prefix recall — max](figures/retrieval-pool-recall-max.svg)

[Open SVG](figures/retrieval-pool-recall-max.svg) · Source: `data/hybrid-retrieval.json`

### Agreement with static Bliss

![Agreement with static Bliss](figures/retrieval-rank-vs-bliss.svg)

[Open SVG](figures/retrieval-rank-vs-bliss.svg) · Source: `data/hybrid-retrieval.json`

### Fixed query-local fusion

![Fixed query-local fusion](figures/retrieval-fusion-overlap.svg)

[Open SVG](figures/retrieval-fusion-overlap.svg) · Source: `data/hybrid-retrieval.json`

### Matched candidate budgets — mean recall

![Matched candidate budgets — mean recall](figures/retrieval-hybrid-budget-mean.svg)

[Open SVG](figures/retrieval-hybrid-budget-mean.svg) · Source: `data/hybrid-retrieval.json`

### Matched candidate budgets — min recall

![Matched candidate budgets — min recall](figures/retrieval-hybrid-budget-min.svg)

[Open SVG](figures/retrieval-hybrid-budget-min.svg) · Source: `data/hybrid-retrieval.json`

### Candidate budget — change relative to Bliss-only

![Candidate budget — change relative to Bliss-only](figures/retrieval-hybrid-budget-delta.svg)

[Open SVG](figures/retrieval-hybrid-budget-delta.svg) · Source: `data/hybrid-retrieval.json`

### Candidate-admission source reads

![Candidate-admission source reads](figures/retrieval-source-draws.svg)

[Open SVG](figures/retrieval-source-draws.svg) · Source: `data/hybrid-retrieval.json`

### Observed full-ranking retrieval timing

![Observed full-ranking retrieval timing](figures/retrieval-observed-timing.svg)

[Open SVG](figures/retrieval-observed-timing.svg) · Source: `data/hybrid-retrieval.json`

## Human pilot

### All 12 pairs — rank agreement with ratings

![All 12 pairs — rank agreement with ratings](figures/human-full_12-correlations.svg)

[Open SVG](figures/human-full_12-correlations.svg) · Source: `data/human-pilot-replay.json`

### Music-only 11 pairs — rank agreement with ratings

![Music-only 11 pairs — rank agreement with ratings](figures/human-music_11-correlations.svg)

[Open SVG](figures/human-music_11-correlations.svg) · Source: `data/human-pilot-replay.json`

### Sensitivity to the declared nonmusic pair

![Sensitivity to the declared nonmusic pair](figures/human-nonmusic-exclusion-shift.svg)

[Open SVG](figures/human-nonmusic-exclusion-shift.svg) · Source: `data/human-pilot-replay.json`

### Full 12 — Genre/style

![Full 12 — Genre/style](figures/human-full_12-loo-1.svg)

[Open SVG](figures/human-full_12-loo-1.svg) · Source: `data/human-pilot-replay.json`

### Full 12 — Mood/energy

![Full 12 — Mood/energy](figures/human-full_12-loo-2.svg)

[Open SVG](figures/human-full_12-loo-2.svg) · Source: `data/human-pilot-replay.json`

### Full 12 — Timbre

![Full 12 — Timbre](figures/human-full_12-loo-3.svg)

[Open SVG](figures/human-full_12-loo-3.svg) · Source: `data/human-pilot-replay.json`

### Full 12 — Next-track

![Full 12 — Next-track](figures/human-full_12-loo-4.svg)

[Open SVG](figures/human-full_12-loo-4.svg) · Source: `data/human-pilot-replay.json`

### Music-only 11 — Genre/style

![Music-only 11 — Genre/style](figures/human-music_11-loo-1.svg)

[Open SVG](figures/human-music_11-loo-1.svg) · Source: `data/human-pilot-replay.json`

### Music-only 11 — Mood/energy

![Music-only 11 — Mood/energy](figures/human-music_11-loo-2.svg)

[Open SVG](figures/human-music_11-loo-2.svg) · Source: `data/human-pilot-replay.json`

### Music-only 11 — Timbre

![Music-only 11 — Timbre](figures/human-music_11-loo-3.svg)

[Open SVG](figures/human-music_11-loo-3.svg) · Source: `data/human-pilot-replay.json`

### Music-only 11 — Next-track

![Music-only 11 — Next-track](figures/human-music_11-loo-4.svg)

[Open SVG](figures/human-music_11-loo-4.svg) · Source: `data/human-pilot-replay.json`

## October R7 (original documented values)

### R7 — teacher-neighbor overlap

![R7 — teacher-neighbor overlap](figures/r7-teacher-neighbors.svg)

[Open SVG](figures/r7-teacher-neighbors.svg) · Source: `originals/bliss-mood-poc/docs/wp3-r7-real-results-and-next-quality-gate-20261030.md`

### R7 — changes relative to original Bliss

![R7 — changes relative to original Bliss](figures/r7-student-neighbor-deltas.svg)

[Open SVG](figures/r7-student-neighbor-deltas.svg) · Source: `originals/bliss-mood-poc/docs/wp3-r7-real-results-and-next-quality-gate-20261030.md`

### R7 — global teacher-distance change

![R7 — global teacher-distance change](figures/r7-global-spearman-delta.svg)

[Open SVG](figures/r7-global-spearman-delta.svg) · Source: `originals/bliss-mood-poc/docs/wp3-r7-real-results-and-next-quality-gate-20261030.md`

### R7 — global teacher-distance agreement

![R7 — global teacher-distance agreement](figures/r7-global-spearman.svg)

[Open SVG](figures/r7-global-spearman.svg) · Source: `originals/bliss-mood-poc/docs/wp3-r7-real-results-and-next-quality-gate-20261030.md`

## Separate Guidance engineering

### Lossless consumer projection

![Lossless consumer projection](figures/engineering-projection-size.svg)

[Open SVG](figures/engineering-projection-size.svg) · Source: `engineering-data/projection-report.json`

### Projection A/B — Prepare

![Projection A/B — Prepare](figures/engineering-ab-prepare_ms.svg)

[Open SVG](figures/engineering-ab-prepare_ms.svg) · Source: `engineering-data/projection-ab-report.json`

### Projection A/B — full session

![Projection A/B — full session](figures/engineering-ab-session_ms.svg)

[Open SVG](figures/engineering-ab-session_ms.svg) · Source: `engineering-data/projection-ab-report.json`

### Projection A/B — individual sessions

![Projection A/B — individual sessions](figures/engineering-ab-samples.svg)

[Open SVG](figures/engineering-ab-samples.svg) · Source: `engineering-data/projection-ab-report.json`

### Full-library baseline — phase timing

![Full-library baseline — phase timing](figures/engineering-baseline-phases.svg)

[Open SVG](figures/engineering-baseline-phases.svg) · Source: `engineering-data/pi-phase-timing.json`

### Physical Pi — read vs SHA-256

![Physical Pi — read vs SHA-256](figures/engineering-io-hash.svg)

[Open SVG](figures/engineering-io-hash.svg) · Source: `engineering-data/pi-io-profile-20261215-172640-8caaa120.json`

### Earlier native sidecar smoke sessions

![Earlier native sidecar smoke sessions](figures/engineering-earlier-smoke.svg)

[Open SVG](figures/engineering-earlier-smoke.svg) · Source: `engineering-data/guidance-real-sidecar-smoke.json + engineering-data/guidance-real-sidecar-smoke-pi.json`
