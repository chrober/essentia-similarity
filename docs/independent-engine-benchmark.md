# Independent Bliss / Essentia benchmark (local research)

## Latest measured evidence

[First real-library independent retrieval results — 11 December 2026](independent-engine-benchmark-results-2026-12-11.md): 237 eligible tracks, ten seeds, all seven methods with complete coverage. See the measured overlap matrix, timings, interpretation and next experiment gates. No production metric selected.

## Scope

This benchmark builds on the exact-eligible-retrieval experiment. It does not install a plugin, run the analyser, connect to Lyrion, modify a queue, fit a metric, or upload any private data. The PowerShell launcher builds the local Rust research executable and invokes a standard-library Python orchestrator. Cargo may resolve/download build dependencies if not cached; no music database is passed to the build. The current workspace has no committed Cargo.lock, so record the actual local build and lockfile when reproducing timings; the branch does not claim hermetic reproducibility.

The baseline is **static weighted squared Euclidean geometry**, not a copy of the full mixer. The 23 exact TracksV2 feature columns, coordinate multiplication by the weight and the squared Euclidean search were verified against [bliss-mixer db.rs](https://github.com/chrober/bliss-mixer/blob/5f2430aae765521f71cb6cae47c90c7d3eff1fcc/src/db.rs#L30-L76) and [tree.rs](https://github.com/chrober/bliss-mixer/blob/5f2430aae765521f71cb6cae47c90c7d3eff1fcc/src/tree.rs#L39-L58). Default weights are all one; use a private JSON array of 23 nonnegative numeric weights in that column order to compare another static setting. The Python baseline rounds coordinates and weighting to float32, accumulates squared distances in float64 and does exhaustive top-K selection. No claim of bit-for-bit parity with the Rust KD-tree at distance ties. Adaptive weights, learned matrices, forest selection, host exclusions, shuffle and guidance are outside scope.

## Inputs and privacy

- Existing standalone, quiescent Bliss and Essentia-v3 SQLite snapshots, ideally produced using SQLite backup; no -wal/-shm/-journal companions. Do not copy only the main file of a live WAL database. The source files must remain unchanged during the run; before/after hashes and journal checks detect many accidental changes, not all concurrent modifications. Paths and file hashes are not included in the aggregate report.
- Exact, single-root-compatible keys. Matching keys do not certify equal audio bytes, analysis freshness, or host catalog generation. Duplicate Bliss keys are refused, not silently merged.
- With no manifest, the universe is all nonignored Bliss catalog keys, **not** Bliss-selected candidates. This is a useful full-catalog proxy, but cannot include keys absent from the Bliss catalog. For genuinely independent eligibility, supply a private JSON array of exact keys, including feature-only keys where appropriate. Known ignored Bliss keys are rejected. The caller owns eligibility; actual Lyrion virtual-library/exclusion semantics are not validated here.
- One explicit model key per head; automatic selection is permitted only when a single model key is present for the head. Multiple model keys require explicit selection. An unvalidated head is refused unless the user opts in to experimental preview.
- A private, existing local output directory outside Git and synchronized folders, with appropriate Windows ACLs. Temporary requests and per-query native outputs are deleted after use. Unix aggregate output is created with mode 0600. The report still contains descriptive data about the private library: review before sharing.

## Windows run

Prerequisites: updated dedicated benchmark branch, Git, Rust/Cargo and Python 3.10+ already available. Do not switch a dirty checkout or run on a live Pi database. Run this from PowerShell, replacing only the three local paths with actual **existing snapshot files and private directory**:

```powershell
& 'D:\LMS\essentia-similarity\scripts\run_independent_engine_benchmark_windows.ps1' `
    -BlissDb 'D:\Private\bliss-snapshot.db' `
    -FeatureDb 'D:\Private\essentia-features-v3.db' `
    -PrivateOutputDir 'D:\Private\essentia-benchmark' `
    -Seeds 3 -TopK 50
```

Optional: -EligibleManifest (JSON array), -Weights (23-element JSON array), -GenreModelKey, -MoodthemeModelKey, -ExperimentalPreviewOptIn, -Seed, -TimeoutSeconds. First run three prospectively selected seeds; select more only after reviewing coverage and timing. No new analysis is needed. The launcher does not fetch or update Git, does not overwrite previous reports, and does not change branches.

## Measurements and interpretation

Each seed is selected using SHA-256 of the fixed sampling seed and exact key before scoring. The identical sorted eligible universe minus that seed is passed to all seven methods (Bliss static and three native Rust metrics for each of Genre87 and Mood56). Missing anchors remain in denominators. Missing or incompatible candidate rows remain unavailable, never zero-score. Top-K overlap is reported for all 21 method pairs, only on queries where both returned K items. Different feature coverage may drive apparent unique discoveries; these counts do not prove superior musical selections. Equal scores use manifest ordinals as tie breakers. No common-coverage-only retrieval ranking or rank correlation beyond Top-K is claimed.

The output includes macro descriptive counts, coverage, overlap and unique top-K counts, per-method query timing statistics and Python runner lifetime peak RSS/working set when available. It does **not** include song keys, individual rankings, model fingerprints, raw vectors, paths, or database hashes. Bliss data loading is timed separately. The baseline uses preloaded Python coordinates; Rust opens the database and decodes rows in a fresh process for every query. Native internal time and child-process wall time are separate; OS caches are not controlled. Do not interpret these numbers as comparative production engine latency, cold/warm cache benchmarks, or an end-to-end Raspberry Pi estimate. Per-engine peak memory is deliberately null pending a defensible instrumentation method; the Python runner peak is not an engine peak.

The CI suite constructs fictional snapshots, calls the real native retrieval binary and tests catalog proxy, explicit feature-only eligibility, unavailable anchors, model ambiguity, duplicate identities, frozen inputs, fixed overlap denominator and no-overwrite behavior. This is software verification only, not a real-library result. No production metric is selected. Next measure actual local retrieval, then plan an independent reference/listening study and host-neutral engine integration.

## Failure diagnostics

A refused run reports a fixed diagnostic stage and reason, e.g. `bliss_snapshot: sqlite_companion_present_wal`, `bliss_catalog: bliss_duplicate_exact_key`, `eligibility: eligible_manifest_contains_ignored_bliss_keys`, or `essentia_models: genre_multiple_model_keys_select_explicitly`. Native query failures identify only the seed ordinal, head, metric and an allowlisted code. Raw SQLite exceptions, track keys, model fingerprints, private paths and arbitrary native stderr are never printed. Do not remove WAL/journal files or relax eligibility checks to bypass a refusal. Resolve the specific input issue first.

## Candidate-pool recall experiment

Use the existing release executable and add `--bliss-pool-sizes 20 50 100 200` with `--top-k 20`. The orchestrator computes the longer static Bliss ranking once per seed, retains the original Top-K comparisons, and reports for each native Essentia method how many of its independently retrieved Top-K tracks occur in each Bliss prefix. A query is comparable only when both the requested Bliss depth and Essentia K are available. No imputation, clamping, or private rank rows. Report mean/min/median/max recovery, recall fraction, outside-pool counts and comparable/unavailable query counts. This measures opportunity for reranking, not actual Guidance improvement or live-host recall. Different eligible/covered universes limit interpretation. K=20 recovery at depth 20 must equal the corresponding original overlap.

For the previously verified 240-track R6 cohort, use `--original-tracks <exact-240-tracks.txt> --original-plan <private-scan-plan.json>` instead of `--eligible-manifest`. The Python orchestrator checks the original UTF-8 bytes against the recorded SHA-256, verifies 240 unique keys, removes exactly those flagged Ignore=1 in the already-loaded Bliss snapshot, and records aggregate original/excluded/admitted counts. It never writes a replacement manifest or alters original inputs. Missing feature rows remain in the eligibility universe. This reproduces the manual preparation used for the December 11 run; changes to exclusions can change the derived seed set. Keep the same frozen snapshots, sampling seed and K for comparable results.

## Full-ranking agreement and experimental fusion

Opt in with `--full-ranking-fusion` for the same cohort; bounded to 2–1000 candidates per seed by the native exact retrieval contract. This requests all scores from the existing executable, without new audio analysis or a new native binary. The existing seven Top-K results, overlap and recall remain comparable. Bliss negative squared distances are oriented higher-is-better. For each of 21 baseline pairs, compute Spearman as Pearson correlation of exact-score midranks on the complete identical candidate set, not just common Top-K. Missing candidates or constant scores cause abstention; no imputed ranks or arbitrary tie-breaking in correlation. Aggregate min/median/max/mean and available query counts; no significance test across dependent queries.

Four unfitted alternatives: equal Genre/Mood centered-cosine midrank-percentile mean, equal Genre/Mood centered-cosine min-max mean, and corresponding Bliss/Genre/Mood means with fixed weights 0.5/0.25/0.25 (equal engine-level weight, not a learned optimum). Midrank percentile = (ascending average rank - 1)/(N - 1); min-max = (score - query min)/(query max - query min). Both use query-local normalization, not calibrated pairwise metrics. Every required input must cover all candidates and be nonconstant; no weight redistribution. Sort fused score descending, then exact key ordinal; ties in final fused scores are possible and distinct score counts are reported. Compare each fusion Top-K against each of seven reference Top-K sets only for complete reference inputs. Report overlap and fusion-only counts, not musical quality. No candidate union budget experiment yet. The initial centered-cosine references and fixed weights are research decisions; do not select a winning metric from agreement alone.

All score/rank maps remain in memory or the existing short-lived private native request/report files. The aggregate contains only summary statistics, definitions and counts. Full-rank mode changes the heap/output depth and thus timing; do not compare its timing directly with the earlier Top-20 run. See the [real-data results](independent-engine-benchmark-results-2026-12-11.md) for prior evidence.
