# First real-library independent retrieval results — 11 December 2026

Status: **completed exploratory real-data benchmark; no production metric or musical-quality winner selected.** Source: operator-supplied aggregate JSON and successful Windows console output, 11 December 2026. All numbers below derive from that report; the raw private inputs and track-level rankings are not published.

## Protocol and provenance

- Original frozen R6 240-song research cohort, verified against its original manifest SHA-256. Three tracks had Bliss Ignore=1 and were excluded before scoring; 237 remained. Original inputs unchanged. This is a derived exploratory cohort, not a new independent holdout.
- Exact original UTF-8 keys were converted directly to a plain JSON array using Python (the initial PowerShell-generated JSON was rejected). No fuzzy matching or replacement tracks.
- Ten reference seeds selected prospectively by SHA-256 of sampling seed 20261210 and exact key. All seven methods independently score the identical 236 other candidates per seed. K=20. Static Bliss23 weights all 1.0; weighted squared Euclidean geometry on f32 coordinates, accumulated in Python f64. Essentia uses the native Rust exact retrieval executable.
- Both Genre87 and Mood56 are experimentally unvalidated against the Essentia reference; explicit preview opt-in used. Exact key agreement does not certify audio-byte identity or live host eligibility.
- Benchmark script revision [146f8e9](https://github.com/chrober/essentia-similarity/commit/146f8e935c01e13adc24511817e1a399fb9d00b4); release binary built before the diagnostics-only update. Exact binary fingerprint and Cargo.lock not recorded in aggregate. Report schema: essentia-bliss-independent-retrieval-benchmark-v1.
- Bliss catalog has 65,136 nonignored and 2,317 ignored rows, but only 237 tracks were admitted to this experiment. Do not extrapolate coverage or performance to the whole catalog.

## Execution evidence

All seven methods: 10/10 available anchors, 10/10 full Top-20 results, 236/236 scores per query, 100% coverage, no unavailable reasons. 70 retrieval queries, 16,520 candidate score evaluations (not independent observations). Source database hashes unchanged; no playlist or queue mutation. Both model validation flags false.

## Mean Top-20 intersection across ten seeds

Each cell is mean number of common tracks / 20, not rank correlation or Jaccard set similarity. All 21 pairs have ten comparable queries. Diagonal is 20 by definition.

| Method | Bliss | G-Cos | G-CC | G-Jac | M-Cos | M-CC | M-Jac |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bliss | 20 | 4.2 | 4.5 | 4.3 | 4.6 | 4.5 | 5.0 |
| G-Cos | 4.2 | 20 | 19.2 | 16.4 | 9.9 | 9.5 | 10.1 |
| G-CC | 4.5 | 19.2 | 20 | 16.0 | 9.9 | 9.5 | 10.0 |
| G-Jac | 4.3 | 16.4 | 16.0 | 20 | 10.6 | 9.8 | 10.7 |
| M-Cos | 4.6 | 9.9 | 9.9 | 10.6 | 20 | 18.4 | 13.8 |
| M-CC | 4.5 | 9.5 | 9.5 | 9.8 | 18.4 | 20 | 12.9 |
| M-Jac | 5.0 | 10.1 | 10.0 | 10.7 | 13.8 | 12.9 | 20 |

G=Genre87, M=Mood56, Cos=cosine, CC=centered cosine, Jac=weighted Jaccard.

| Essentia vs Bliss | Shared mean | Shared min–max | Shared % | Essentia-only mean | Essentia-only % |
|---|---:|---:|---:|---:|---:|
| G-Cos | 4.2 | 0–8 | 21 | 15.8 | 79 |
| G-CC | 4.5 | 0–8 | 22.5 | 15.5 | 77.5 |
| G-Jac | 4.3 | 2–7 | 21.5 | 15.7 | 78.5 |
| M-Cos | 4.6 | 1–9 | 23 | 15.4 | 77 |
| M-CC | 4.5 | 1–9 | 22.5 | 15.5 | 77.5 |
| M-Jac | 5.0 | 2–9 | 25 | 15.0 | 75 |

Uniform independent random Top-20 lists from 236 candidates would have expected intersection 400/236 = 1.695 (8.47% of K). This is a descriptive chance reference, not a significance test or null model of the actual dependent rankings.

## Timing (Windows, observed only)

| Method | Internal median ms | Internal min–max ms | Fresh process median ms |
|---|---:|---:|---:|
| Bliss | 1.899 | 1.863–3.060 | n/a |
| G-Cos | 10.5 | 9–17 | 49.544 |
| G-CC | 10 | 10–11 | 50.645 |
| G-Jac | 10 | 9–11 | 49.795 |
| M-Cos | 9 | 8–10 | 47.759 |
| M-CC | 8 | 7–14 | 47.805 |
| M-Jac | 8 | 8–9 | 49.032 |

Bliss snapshot load 2453.632 ms; runner peak resident memory 170,782,720 bytes (~162.9 MiB), per-engine peak memory unavailable. Native fresh-process maximum 242.442 ms for G-Cos. Bliss uses preloaded Python coordinates; Rust opens SQLite, decodes vectors and selects exact Top-K on each query. OS cache uncontrolled. Not a production KD-tree comparison, cold/warm study, Pi measurement or full-library scaling result.

## Interpretations and decisions

1. **Keep both integration roles.** Essentia Top-20 lists differ from Bliss by 75–79% despite complete coverage. This supports investigating independent candidate generation and optional guidance; it does not demonstrate better music, nor absence of these tracks from a larger Bliss shortlist.
2. **Do not create separate Guidance channels for cosine and centered cosine.** Within Genre they share 96% of Top-20, within Mood 92%. These are closely related retrieval alternatives in this cohort, not proven mathematically interchangeable or independent evidence. Keep both in research; use centered cosine as a provisional experimental reference, not a selected production metric.
3. **Retain weighted Jaccard as challenger.** Genre overlap with cosine/centered cosine 82%/80%; Mood 69%/64.5%. Differences do not rank quality.
4. **Keep Genre and Mood separate.** Across nine cross-head comparisons overlap is 47.5–53.5%; this supports investigating independent configurable channels and fusion, not a claim of statistical independence or calibrated confidence. Shared encoder and correlated evidence require care.
5. **No premature ANN or production activation.** Exact retrieval works on this cohort; measure actual larger-library cost and persistent/cache alternatives first. No active signed Guidance signals or selected General Metric.

## Next experiments (planned, not implemented)

- Automate SHA-256 verification, Python UTF-8 manifest conversion and exact Bliss Ignore filtering with aggregate exclusion counts; preserve original cohort and all existing guards. No new audio scan required for this increment.
- Candidate-pool recall: for each independent Essentia Top-20, measure fraction contained in Bliss Top-20/50/100/200 on identical eligible candidates. Record denominators, seed-level aggregate distribution and coverage. This distinguishes guidance reranking opportunity from independent retrieval opportunity. Do not treat Top-20 disagreement alone as a hard retrieval limit.
- Test Genre/Mood rank fusion over full common candidate rankings as a scale-free local ranking baseline; separately test explicitly defined normalized score fusion with frozen parameters and no raw-score comparability assumption. Include single-head references and exploratory Bliss/Essentia fusion. Do not fit or deploy on these ten queries. Query-local ranks are not globally calibrated pair scores.
- Independent human/reference quality evaluation, with artist/recording group separation and uncertainty, before selecting metrics or calibrating channels. Prior explored data remain exploratory. Personal Metric remains a distinct future learning objective.
- Larger catalog benchmark only after verifying actual feature coverage and exact eligibility, including real performance and memory instrumentation. Generic SPI work and real Lyrion passive integration remain separate; no main merge or deployment implied.
