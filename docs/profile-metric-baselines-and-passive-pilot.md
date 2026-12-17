# Profile metric baselines and passive integration gates (10 December 2026)

**Research branch only.** Essentia is intended to provide both optional Guidance
and, later, an independent similarity engine. Neither role is production-ready.
This increment does not change SPI, host selection, scanner schema, provider
availability, or playlist/queue state. The independent guidance overhaul is
in progress in the design/host repositories; do not merge or rebase those
branches from here.

## M1 — What the implementation actually compares

The scanner records all 87 Genre or 56 Mood/Theme sigmoid activations in
SQLite v3, not just winning labels. Each profile is independently versioned
with its model key, ordered labels, preprocessing, aggregation and validation
status. They are multi-label outputs, not categorical probability distributions.
The voice head is a separate softmax capability; do not feed it into this
profile-comparison contract. Direct 1280D encoder representations have a separate
research contract, are not supported by this SQLite accessor, and are not
silently substituted for either classification head.

| Local research metric ID | Larger means | Range |
| --- | --- | --- |
| affine_cosine_v1 | closer vector direction, (1+cosine)/2 | [0,1] |
| affine_centered_cosine_v1 | closer per-vector mean-centered direction, (1+cosine)/2 | [0,1] |
| affine_rms_v1 | lower activation RMSE, 1-RMS | [0,1] |
| weighted_jaccard_v1 | sum of per-label minima / sum of maxima | [0,1] |
| top_label_match_v1 | same maximum-activation class index (first index wins a tie) | 0 or 1 |
| top6_cutoff_jaccard_v1 | weighted Jaccard after keeping top six values >= 0.10 | [0,1] or abstention |
| top6_ranked_jaccard_v1 | weighted Jaccard of top six values, no cutoff | [0,1] or abstention |
| top12_ranked_jaccard_v1 | weighted Jaccard of top twelve values, no cutoff | [0,1] or abstention |

The seven non-top-label formulas follow the existing
[Python evaluation](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/scripts/evaluate_similarity.py).
The local Rust CLI maps cosine and historical signed RMS monotonically to
[0,1] for its ranking summary; the value is **not** a probability or a signed
Guidance signal. The pre-existing cosine norm and variance guards are preserved;
this is formula/reference-vector equivalence, not claimed bit-for-bit parity
across every implementation and vector. All comparison candidates must have the
same verified model key and class order. Finite, bounded, non-degenerate vectors
are required; ties use original class order; both-empty cutoff overlap
abstains. The whole-query neutral fallback is unchanged for the existing
shadow CLI. Never interpret missing evidence as zero similarity.

The old public `Metric` enum/parser and geometry contract remain unchanged,
so this PR does not implicitly extend the native Guidance adapter's capabilities.
The separate `research::ProfileMetric` is used by the standalone shadow CLI.
No new provider channels have been declared. Unit tests use exact binary
fractions and compare all metrics, test invalid vectors and top-K ties, and
exercise real SQLite-v3 fixtures without file mutations. This is a technical
baseline, not a human listening evaluation.

## Evidence to retain (do not rerun or retune blindly)

| Research question | Existing result | Limitation |
| --- | --- | --- |
| Coarse Genre retrieval (FMA, later catalogue-screened validation 80 tracks) | Centered cosine P@5 0.3225, cosine 0.3200, weighted Jaccard/RMS 0.3000 | Earlier unfiltered cohort differs; official TEST reserved; encoder-training overlap not disproven |
| Human VA proximity (DEAM, 240 filtered tracks) | Mood weighted Jaccard rho 0.2888, cosine 0.2868, centered 0.2813 | Proxy for Mood/Theme, not general music/transition quality |
| General human odd-one-out (MTT, same 293 unique-majority triplets) | Mood centered 193/293; Mood cosine 192/293; Genre cosine 191/293; Embedding1280 cosine 182/293 | Explored set; shared artists/songs; no independent MTT holdout; one-count difference not a win |
| Local human pilot (11 music-only pairs from 12 already rated by one listener) | Mood centered next-track rho 0.769463; Embedding1280 timbre rho 0.765707, mood/energy rho 0.410857 | Deliberately model-selected single-listener diagnostic; symmetric score does not encode transition direction |

References:
[Cross-dataset evidence](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/similarity-cross-dataset-evidence-2026-10-21.md),
[representation comparison](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/similarity-three-representation-approaches-handover-2026-10-21.md),
[local pilot stability](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e3-local12-stability-real-results-20261030.md),
[MTT source limitation](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e2-mtt-source-and-cache-diagnostics-20261030.md).

There is **no selected General Metric**. Prefer the three full-profile metrics
(cosine, centered cosine, weighted Jaccard) as initial head-specific
challengers; RMS, exact label and sparse variants are controls. Do not mix
metrics' raw values across heads, infer confidence from magnitude, or use MTT
again as an unseen holdout. The existing official MTT audio transport stress
test reached only 7/30 verified clips, and historical aggregate-only
artifacts cannot reconstruct new fusion results. Do not relaunch the full
1,019-clip pipeline without an access/rights gate. Do not request more listening
from the user as a prerequisite to the first technical pilot.

Next independent evaluation: freeze objective-specific hypotheses, source
model keys, candidate and anchor identities, training/validation/test groups
by recording/artist (and album where appropriate), and abstention/tie handling
before scoring. Report per-objective performance, coverage and paired
uncertainty on common cohorts; abstentions must not disappear from denominators.
Use existing private inputs locally and retain aggregate-only public evidence.
A future private score export must have explicit research opt-in, bounded
content and private local output; never expose track IDs, paths, scores or
ratings through normal logs, CI artifacts or the SPI's active signals.

### Run the current technical baselines

```sh
cargo test --workspace --all-targets
cargo fmt --all -- --check
cargo run -p essentia-similarity-shadow -- --request /trusted/local/request.json
```

Use the existing request format in README, exact model key and one frozen
seed plus 2–50 genuinely host-admitted candidates. For comparing metrics,
reuse the same immutable SQLite snapshot, keys and baseline ranks; change
only the versioned metric ID. Run independently for Genre and Mood.
The output remains aggregate-only, so rank-summary comparisons alone cannot
measure agreement with individual human judgments. The separate private comparison mode below now adds the candidate-level
research export; no full-library retrieval engine is implemented.

### M3 preparation — private paired comparison

Use the separate local command to compare both heads and all eight frozen
metrics on the same candidate pool, in one read-only SQLite transaction.
The original `--request` command still produces only aggregate diagnostics.

```powershell
cargo run -p essentia-similarity-shadow -- --compare-request 'D:\Private\comparison-request.json' --private-report 'D:\Private\comparison-result.json'
```

The example paths are placeholders. Run from the repository root, using an
already existing trusted, access-controlled local directory outside the
repository, synchronization folders, and CI artifacts. The output must
be an absolute path to a **new** file. On Unix it is created with mode
0600 (subject to umask); on Windows access protection relies on the
directory's inherited ACL. The process does not set Windows ACLs. This
is a private local research tool, not a sandbox or server endpoint.

Request example (fictional identifiers and model keys; replace with exact
values from the already-admitted cohort and immutable snapshot):

```json
{
  "schema": "essentia-private-profile-comparison-v1",
  "mode": "shadow_only",
  "private_scores_opt_in": true,
  "experimental_preview_opt_in": false,
  "feature_database": "D:/Private/features-v3.db",
  "anchor_track_file": "music/seed.flac",
  "genre_model_key": "exact-genre-model-fingerprint",
  "moodtheme_model_key": "exact-mood-model-fingerprint",
  "candidates": [
    {"candidate_id":"c1","track_file":"music/a.flac","baseline_rank":0,"admitted_by_host":true},
    {"candidate_id":"c2","track_file":"music/b.flac","baseline_rank":1,"admitted_by_host":true}
  ]
}
```

The caller is responsible for authentic host admissions, exact key mapping and
a consistent source snapshot. The standalone tool checks envelope and feature
compatibility; the admission boolean is not itself proof of LMS membership.
Do not pass browser requests, arbitrary paths or live production state.
The result contains 16 metric/head combinations, with each candidate's
zero-based baseline rank, raw geometric score or null, zero-based shadow rank
or null, and an unavailable reason where relevant. It deliberately omits
track keys, candidate IDs, seed identity and source paths. Join with the
private input using baseline rank. Equal scores retain baseline order.
If one or more scores are unavailable, report the valid observations and
coverage but set **all shadow ranks for that metric/head to null**; do not
rank a reduced cohort. An absent value is never substituted with zero.
Both head model keys and anchor availability/validation status are retained
for reproducibility. The raw geometric values are not comparable across
metrics or heads and are never active signals.

The output is capped at 256 KiB; the request at 100,000 bytes and 50
candidates. Existing files are never overwritten. Stdout reports only a
candidate count on success, and stderr uses stable non-sensitive error
codes. Do not upload the report or input, even though the report uses
ordinals rather than song names: together they contain private research
information. No audio inference or database writes take place. This mode
does not measure human agreement without an independent reference, does not
select a production metric, and does not change the native provider's
`signals=[]` contract.

### M3 preparation — aggregate comparison statistics

The standard-library Python summarizer reads the existing private report without
touching its source database. Run locally (example paths):

```powershell
python scripts/summarize_private_comparison.py --report 'D:\Private\comparison-result.json'
```

It validates the two heads, all eight metrics, common candidate ordinals,
score ranges, coverage, complete-pool status and deterministic shadow ranks.
It reports 16 metric summaries and all 120 unordered metric/head pairs:
coverage, score distribution (linear-interpolated quartiles), distinct score
counts, tie-aware Spearman correlation, and top-3/5/10 overlaps (clamped to
pool size, deduplicated). Spearman uses average ranks for ties, not the
Bliss-based tie breaker; constant vectors yield null. Positive correlation
with Bliss means higher geometric scores correspond to earlier Bliss ranks.
All rank/correlation comparisons require a complete common cohort; missing
scores are not imputed. Top-K uses the deterministic Bliss tie breaker, and
flags a score tie crossing the boundary. Complete-pool overlap at K=N is
trivial, not evidence of agreement. A correlation of 1 does not establish
musical utility. Distributions are not calibration. No ranking winner is
selected, no scores are blended, and cross-head dependence is descriptive.

The JSON output omits track IDs, paths, model fingerprints, individual
score/rank rows and unavailable reason strings. Even aggregates can reveal
extreme scores in a small pool; keep them local and review before sharing.
The tool does not write files or upload data. CLI tests use synthetic inputs
only. A later multi-seed/cohort analysis must preserve model provenance and
separate artist/recording groups rather than treating candidates as
independent listening judgments.

## M2 — Real Lyrion passive integration (prepared, not executed)

Existing [Lyrion provider Draft PR #1](https://github.com/chrober/lms-guidance-essentia/pull/1)
and [native provider Draft PR #1](https://github.com/chrober/bliss-guidance-essentia/pull/1)
implement the manual neutral SPI pilot. Their recorded CI verifies a
real JSONL host/native path on synthetic fixtures and a separate Lyrion 9.1.2
Docker catalog scan of three original generated WAVs. It does NOT prove
in-process Track objects combined with actual Windows-analyzed music features.

Use the [real catalog gate](https://github.com/chrober/lms-guidance-essentia/blob/feat/essentia-guidance-integration-design/docs/real-lyrion-catalog-identity-20261101.md),
[manual pilot runbook](https://github.com/chrober/lms-guidance-essentia/blob/feat/essentia-guidance-integration-design/docs/manual-windows-sidecar-passive-pilot-20261031.md)
and [scanner runbook](https://github.com/chrober/essentia-analyser/blob/feat/scan-audio-stability-guard/docs/windows-manual-offline-scan-first-integration-20261031.md).
The [revised SPI design and implementation plan](https://github.com/chrober/bliss-similarity-design/tree/0c2e4debd964)
are planning inputs, not evidence that the revised SPI has shipped.

| Gate | Required evidence |
| --- | --- |
| M2a — isolated real object test | Resolve actual Slim::Schema::Track objects from the disposable LMS catalog, independently check their URL/path/urlmd5; negative tests for missing, ambiguous or mismatched identity; never a public web route. |
| M2b — real imported features | Read-only consistent Windows-generated SQLite-v3 snapshot with actual Genre/Mood heads for one seed and 2–50 admitted candidates, one verified root mapping, exact source/model keys and class order. Synthetic WAVs/fixtures may test software only; they do not prove actual model quality. |
| M2c — passive lifecycle | Use pinned native executable and generic host contract at the SPI revision selected by the other agent; pass anchors and resources, run describe/prepare/score/close with signals=[]; preserve ordinary provider unavailable status; verify cleanup on success and failures. |
| M2d — deployment checks | After explicit authorization, verify target ARM build, memory/time budget and resource cleanup in an isolated Pi environment; no production queue, settings or analysis jobs. |

The initial single-root file-size/hash-format pilot is not proof of actual
source-byte parity or shared catalog generation. Full content attestation,
multiple-root mapping and production data freshness remain separate gates.
Missing feature rows remain neutral; do not demand a complete 65k-song scan.
The existing passive probe supports one seed only; unsupported multi-seed
or edge contexts must not be silently reduced.

## M3 and later

Build the local private paired-score evaluation and compare actual Bliss
candidate rankings with each head on identical eligible pools. Separately
evaluate independent exact full-library nearest-neighbor search (measure
before introducing ANN) to detect retrieval bias. A future general and
personal metric must share the core and feature reader, but the guidance and
candidate-search adapters have separate contracts. Do not double-count the
same evidence if both roles are enabled.

Active Guidance requires validated score semantics, calibration and opt-in
host policy, and an independent quality gate. A full Similarity Engine
requires generic engine discovery and host-owned eligibility, without requiring
a Bliss feature row; Better Call Bliss's contextual/pairwise transition
capabilities need separate validation. Neither later role is authorized for
activation by this document.
