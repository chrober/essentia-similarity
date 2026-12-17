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

## Follow-up: candidate-pool recall (same day)

Operator run of commit 7ce670f succeeded on the same frozen original manifest (240 keys, 3 ignored, 237 admitted), same seed 20261210, ten anchors, K=20. All seven methods scored all 236 candidates; all 21 overlap means reproduced exactly. All 24 method/depth pairs have ten comparable queries. Database hashes unchanged. The real run used the existing release executable. No individual identities or rankings are published.

Recall(D,K) = |BlissTopD intersection EssentiaTopK| / K. This is directional candidate-set recovery, not rank or score correlation and not human relevance recall. A provider confined to that exact Bliss prefix cannot promote any Essentia targets outside it. A larger pool mechanically increases recall. No universal high/low acceptance threshold is established; any eventual target must be tied to the host pool budget, per-query lower tail and a human-quality objective.

| Method | D=20 | D=50 | D=100 | D=200 |
|---|---:|---:|---:|---:|
| G-Cos | 21% | 46.5% | 71% | 99% |
| G-CC | 22.5% | 47.5% | 72.5% | 99% |
| G-Jac | 21.5% | 46% | 71.5% | 99% |
| M-Cos | 23% | 51.5% | 72% | 98% |
| M-CC | 22.5% | 49.5% | 69% | 98% |
| M-Jac | 25% | 50.5% | 72% | 99% |
| Six-method mean | 22.5833% | 48.5833% | 71.3333% | 98.6667% |
| Uniform random prefix expectation D/236 | 8.4746% | 21.1864% | 42.3729% | 84.7458% |

Across the six methods the mean numbers outside the Bliss pool are 15.4833, 10.2833, 5.7333, 0.2667 respectively. The per-method worst observed recalls at D=20/50/100/200 were G-Cos 0/15/45/90%, G-CC 0/15/45/90%, G-Jac 10/25/40/90%, M-Cos 5/25/45/90%, M-CC 5/20/40/90%, M-Jac 10/25/55/95%. Averages conceal meaningful seed variation. These are shared, dependent seeds, not 60 independent trials.

Bliss prefixes recover more Essentia targets than a uniformly random prefix at every tested depth, descriptively. At D=200 nearly all targets are reachable, but 200 is 84.75% of this tiny candidate universe; in the 65,136-track nonignored catalog, 200 is about 0.31%, and real full-library eligibility/coverage remain unmeasured. No extrapolation of recall or production speed. All earlier limitations remain, including experimental heads, no human relevance labels, no live host filters and static unlearned Bliss baseline.

**Research direction:** keep guidance, independent retrieval and hybrid candidate union as distinct options. Candidate-pool recall evaluates accessibility; tie-aware Spearman on the identical complete candidate set evaluates relative ordering. Neither proves complementary musical value. Next compare full-ranking agreement and fixed rank/score fusion, with missing/constant inputs explicitly unavailable. Candidate-union budget comparisons and independent musical-quality evaluation remain separate future gates. CI at 7ce670f passed Linux and Windows (run 48741240654).

## Follow-up: complete rank agreement and fixed representation fusion (same day)

Operator-supplied successful Windows run of bb11c9a using the previous release executable and identical frozen cohort preparation, seed 20261210, ten anchors, 236 candidates per anchor, K=20. All seven baselines have complete coverage; 21 baseline rank correlations and four fusion variants (28 reference comparisons) each have ten comparable queries. Earlier 21 Top-20 overlap means and all 24 candidate-pool recall means reproduced exactly. Database hashes unchanged. CI at bb11c9a passed Linux and Windows (run 48743225762). No new audio analysis or musical-quality labels.

### Mean Spearman rank correlation

Scores oriented higher-is-more-similar (negative squared distance for Bliss). Correlation is computed per query on complete identical candidate sets using exact-score midranks, then summarized over ten dependent queries. Diagonal 1 by definition. Not a correlation of raw acoustic features, calibrated scores, or human judgments.

| Method | Bliss | G-Cos | G-CC | G-Jac | M-Cos | M-CC | M-Jac |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bliss | 1 | .5295 | .5268 | .5357 | .4722 | .4803 | .5160 |
| G-Cos | .5295 | 1 | .9944 | .9700 | .8264 | .7847 | .8640 |
| G-CC | .5268 | .9944 | 1 | .9650 | .8292 | .7965 | .8585 |
| G-Jac | .5357 | .9700 | .9650 | 1 | .8235 | .7879 | .8655 |
| M-Cos | .4722 | .8264 | .8292 | .8235 | 1 | .9718 | .9289 |
| M-CC | .4803 | .7847 | .7965 | .7879 | .9718 | 1 | .8792 |
| M-Jac | .5160 | .8640 | .8585 | .8655 | .9289 | .8792 | 1 |

Selected per-query distributions (min / median / max): Bliss–G-CC .2970 / .4941 / .8195; Bliss–M-CC -.1786 / .4829 / .8060; G-CC–M-CC .2777 / .8443 / .9368; G-Cos–G-CC .9814 / .9976 / .9992; M-Cos–M-CC .8768 / .9833 / .9924; M-CC–M-Jac .4053 / .9195 / .9907. Thus even mean agreement conceals substantial query dependence, particularly Mood centered cosine. No causal inference or significance test.

### Fusion Top-20 mean intersection (counts, not percentages)

All variants use frozen centered cosine heads. Genre/Mood weights .5/.5; Bliss/Genre/Mood weights .5/.25/.25. Midrank percentile and min-max normalization operate within each query; no fit or calibration. All variants available for all ten seeds.

| Fusion | Bliss | G-Cos | G-CC | G-Jac | M-Cos | M-CC | M-Jac |
|---|---:|---:|---:|---:|---:|---:|---:|
| G+M midrank | 5.3 | 14.2 | 14.2 | 13.7 | 14.2 | 13.8 | 12.9 |
| G+M minmax | 5.2 | 14.0 | 14.0 | 13.8 | 14.7 | 14.4 | 13.3 |
| B+G+M midrank | 11.2 | 8.8 | 9.0 | 9.0 | 10.5 | 9.9 | 9.9 |
| B+G+M minmax | 9.0 | 11.5 | 11.6 | 11.9 | 12.9 | 12.4 | 11.9 |

Mean fusion-only count relative to any individual reference is 20 minus its intersection; not the number outside the union of all references. Mean distinct fused floating-point scores: 191.7 / 236 / 212.3 / 236 respectively (not evidence of meaningful precision or exact mathematical tie counts). Fusion-vs-fusion overlaps and human relevance not measured. Full-ranking mode changes retrieval output depth, so timing is not directly comparable to earlier Top-20 runs.

### Refined interpretation and priorities

- Bliss vs Essentia mean rho .4722–.5357 indicates moderate descriptive ordering agreement alongside 21–25% Top-20 overlap. This strengthens the hypothesis of different ranking signals, not proof of improved musical recommendations.
- Genre vs Mood mean rho .7847–.8655 is strong across complete rankings despite only 47.5–53.5% Top-20 overlap. Revise earlier interpretation: related but nonredundant channels, not independent evidence. Avoid treating two heads as two independent votes or automatically increasing confidence when they agree.
- Cosine and centered cosine remain closely related alternative metrics. Genre Jaccard is also highly correlated across whole rankings; Mood Jaccard is a worthwhile challenger, particularly given seed variability and Top-K differences. Do not select based on agreement with Bliss alone.
- Genre/Mood fusion overlaps each centered head on approximately 69–72% of Top-20, versus 47.5% between the two heads. Fusion is a changed compromise ranking, not a proven improvement. It still shares only about 26% with Bliss. Three-way rank fusion shares 56% with Bliss, minmax 45%, despite identical nominal weights. Normalization affects effective influence: same weights do not guarantee same ranking impact. Neither variant is a calibrated global General Metric, and no winning weights or production channels selected.
- Next prioritize a matched candidate-budget experiment (Bliss-only prefix vs independent Essentia sources vs deduplicated hybrid union under identical total candidate budgets), using the frozen fusion rankings only as descriptive retrieval targets, not truth. Separate head-specific target recovery from fusion-target recovery; report budget, missing/duplicate counts, per-seed distribution. Consider existing independent/reference judgments for quality evaluation before asking for additional manual listening. Prior explored data remain exploratory, no new fitted metric on these ten queries. Larger-library coverage, cost and real host eligibility still unknown. No production deployment, active SPI signals or changes to main.

## Follow-up: matched candidate budgets (same day)

Successful operator run at bbfc207 using the existing release executable. Original 240-key manifest hash verified, 3 ignored, 237 admitted, 10 prospectively selected seeds (20261210), 236 eligible candidates per query, K=20. Complete source coverage and all 4 budgets x 5 strategies x 7 target comparisons have ten comparable queries. Previous overlap, recall and rank correlation summaries reproduced. Database hashes unchanged; no audio-byte identity verification, no queue mutation. CI at bbfc207 passed (run 48744540407). Source: operator-supplied aggregate hybrid-retrieval.json and matching console output; no private rows, paths or identities published.

Five strategies: B=Bliss only, G=Genre CC only, M=Mood CC only, E=alternating Genre/Mood, H=repeating Bliss/Genre/Bliss/Mood. Every turn admits one distinct candidate, refilling duplicate draws from that same source. Fixed start order; at budget 50 hybrid admits 25 Bliss, 13 Genre and 12 Mood. Targets are full-universe Top-20 rankings computed with frozen metrics and query-local normalization, not reranked within pools. GM-R/S=Genre/Mood midrank/minmax fusion; BGM-R/S=three-way midrank/minmax fusion. Values below are mean recovery percentages, not human relevance.

| Budget | Strategy | B | G | M | GM-R | GM-S | BGM-R | BGM-S |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 20 | B | 100 | 22.5 | 22.5 | 26.5 | 26 | 56 | 45 |
| 20 | G | 22.5 | 100 | 47.5 | 71 | 70 | 45 | 58 |
| 20 | M | 22.5 | 47.5 | 100 | 69 | 72 | 49.5 | 62 |
| 20 | E | 21.5 | 71.5 | 72 | 74.5 | 77.5 | 46.5 | 62 |
| 20 | H | 59 | 48.5 | 47 | 51.5 | 54 | 51 | 56 |
| 50 | B | 100 | 47.5 | 49.5 | 53 | 50.5 | 92.5 | 77 |
| 50 | G | 52 | 100 | 82.5 | 100 | 98.5 | 87 | 96 |
| 50 | M | 51.5 | 78.5 | 100 | 99.5 | 98 | 88.5 | 96.5 |
| 50 | E | 51 | 100 | 100 | 99.5 | 100 | 88.5 | 97.5 |
| 50 | H | 100 | 97 | 94.5 | 95.5 | 96.5 | 94 | 96 |
| 100 | B | 100 | 72.5 | 69 | 75.5 | 74 | 100 | 94.5 |
| 100 | G | 75 | 100 | 95.5 | 100 | 100 | 99.5 | 100 |
| 100 | M | 75 | 96 | 100 | 100 | 100 | 99 | 99 |
| 100 | E | 74 | 100 | 100 | 100 | 100 | 100 | 100 |
| 100 | H | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| 200 | B | 100 | 99 | 98 | 99 | 98.5 | 100 | 100 |
| 200 | G | 97.5 | 100 | 99.5 | 100 | 100 | 100 | 100 |
| 200 | M | 97.5 | 100 | 100 | 100 | 100 | 100 | 100 |
| 200 | E | 97 | 100 | 100 | 100 | 100 | 100 | 100 |
| 200 | H | 100 | 100 | 100 | 100 | 100 | 100 | 100 |

### Lower tail and paired differences

At budget 50 hybrid minimum per-seed recall across B/G/M/GM-R/GM-S/BGM-R/BGM-S respectively: 100/85/85/90/90/75/85%. Paired hybrid-minus-Bliss count differences (mean, min, max): B 0/0/0; G +9.9/+2/+14; M +9/+3/+13; GM-R +8.5/+2/+13; GM-S +9.2/+3/+13; BGM-R +.3/-3/+5; BGM-S +3.8/0/+7. Every seed improved for the two heads and both Essentia-only fusion targets; three-way rank target did not uniformly improve. At budget 100 hybrid recovered all targets on all seeds. At budget 20 it lost 8.2 Bliss targets on average (range -10 to -6), and lost one three-way midrank target on average; not a universal win. At 200 essentially saturated. No pooling of correlated targets as independent observations.

### Source-read overhead (mean counts)

| Budget | Essentia duplicate skips | Essentia total draws | Hybrid duplicate skips | Hybrid total draws | Hybrid B/G/M prefix depths |
|---:|---:|---:|---:|---:|---|
| 20 | 4.6 | 24.6 | 3.8 | 23.8 | 10.3/6.3/7.2 |
| 50 | 22 | 72 | 18.2 | 68.2 | 29.4/20.1/18.7 |
| 100 | 58.7 | 158.7 | 70.8 | 170.8 | 65.5/53.4/51.9 |
| 200 | 164 | 364 | 274.9 | 474.9 | 169.1/155.8/150 |

Each single-source strategy reads budget entries with no skips. Source draws count inspected ordered entries (including duplicates), not scored tracks or measured computational work; the simulation has already obtained complete rankings. No speed claim. D=50 is 21.2% and D=100 is 42.4% of 236; results must not be extrapolated to a 65,136-track catalog. Perfect Bliss recovery at D>=50 is structurally guaranteed here by allocating >=20 unique Bliss admissions and retaining skipped duplicates already in the pool. Likewise each head at D>=100 has >=20 unique admissions; perfect fused-target recovery is empirical, not guaranteed. Fixed source order, quotas and fusion weights are unoptimized research choices.

### Research gate: close the descriptive cohort series

Retain independent and hybrid candidate generation as credible architecture options alongside Bliss-only guidance. The 50-candidate hybrid pool gives strong simultaneous accessibility to different reference rankings under equal unique budgets, but gains depend on the target and budget. No inference of human preference, musical superiority, real-host performance or optimal source ratios. Retrieval quotas are distinct from score-fusion weights. Do not select a production metric or activate signals from these results. The cohort has now served its descriptive purpose (coverage, overlap, recall, rank correlation, fusion, matched-budget retrieval); further parameter sweeps on these ten queries are lower priority. Next audit existing human/reference data in bliss-mood-poc for reusable score-level artifacts, provenance, splits, rights and coverage. Evaluate fixed baselines/fusion on appropriate independent quality objectives before fitting a General Metric or personal adaptation. Keep Personal Metric separate and do not treat explored reference sets as fresh holdouts. No additional manual listening or whole-library audio scan requested by this milestone. Real-host lifecycle and large-library cost remain separate technical gates.
