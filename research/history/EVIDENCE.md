# Evidence and decision chain

This synthesis links the original experiments and explains why our
research changed direction. It does not replace the original
documents or reconstruct missing primary data. Use the complete
[SOURCES.md](SOURCES.md) and [GAPS.md](GAPS.md).

## 1. October 17–21: feature acquisition and representation comparison

The original experiment was not merely to optimize the cosine
distance. It was to compare A = semantic Genre87/Mood56 class-score
vectors, B = original pooled Discogs-EffNet1280 audio embedding,
and C = general multi-representation fusion. Voice2 is a separate
softmax head, not an automatic similarity metric. Rust v5 and
native C++ feature parity, pinned models and matching preprocessing
are prerequisites, not musical validation. Preserve the differences
between RMS, cosine, centered cosine and overlap metrics. Low
classifier amplitudes and label interpretation, model-specific
coverage, exact-key joins and abstention were explicitly diagnosed.
No embedding may be reconstructed from head scores.

Original sources: [metric comparison and initial listening](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/similarity-metric-evaluation.md);
[representation comparison](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/similarity-representation-comparison-handover-2026-10-21.md);
[three approaches](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/similarity-three-representation-approaches-handover-2026-10-21.md);
[embedding results](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/similarity-audio-embedding-ab-results-2026-10-21.md);
[fixed rank fusion](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/similarity-fixed-rank-fusion-research-2026-10-21.md);
[cross-dataset evidence](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/similarity-cross-dataset-evidence-2026-10-21.md).
[Original PR16](https://github.com/chrober/bliss-mood-poc/pull/16).
[Static native worker handback PR20](https://github.com/chrober/bliss-mood-poc/pull/20)
and [PR22](https://github.com/chrober/bliss-mood-poc/pull/22) retain
the scanner-side provenance and distribution caveats.

## 2. External quality evidence: no universal winner

The historical WP1-E1 replay verified separate tasks:
MTT 346 questions / 293 decisive / 1019 clips (human odd-one-out);
FMA 80 distinct-artist validation tracks (coarse genre retrieval);
DEAM 240 mood-proxy tracks (human valence/arousal proximity).
MTT Mood centered cosine 193/293, Genre centered cosine 191/293,
embedding 182/293 in the historical audit. FMA and DEAM use different
units and must not be averaged with MTT. See the full original tables.
Keep the official FMA TEST untouched; same-recording Bliss23
availability on the public tasks was not established.
Historical results are already inspected, not new independent evidence.

Fixed query-local rank fusion is not global pairwise calibrated
similarity. Real MTT global pair fusion and DEAM embedding replay
were blocked by source/cache access. MTT stress gate stopped
after 7 successful clips out of 30, not a zero quality score.
Aggregate accuracy cannot reconstruct paired method disagreement
or new fusion predictions. CCMSim E4–E7 audited human annotations,
clip-disjoint split, audio rights/source coverage and public
third-party baselines. Frozen split only 40 test pairs. The
1130-pair replay of 11 published models was NOT our engine;
do not rename CLAP/MERT scores as Essentia scores.

Sources: [complete E1 replay](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e1-verified-public-benchmark-evidence-20261030.md);
[exact source lock](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/research/wp1-e1-external-aggregate-lock-v1.json);
[E2 transport failures](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e2-mtt-source-and-cache-diagnostics-20261030.md);
[E3 paired bounds](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e3-sharp-mtt-paired-bounds-and-existing-pilot-20261030.md);
[E4 metadata](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e4-ccmsim-human-reference-preflight-20261030.md);
[E5 split](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e5-ccmsim-clip-disjoint-split-feasibility-20261030.md);
[E6 rights](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e6-ccmsim-source-coverage-and-audio-rights-gate-20261030.md);
[E7 third-party results](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e7-ccmsim-published-baselines-20261030.md).
Earlier [DEAM](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/deam-similarity-benchmark.md),
[FMA](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/fma-genre-benchmark-plan.md) and
[MTT](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/magnatagatune-paired-analysis-2026-10-21.md) protocols
remain in the source index.

## 3. October human pilot and General/Personal decision

12 deliberately model-selected pairs, 24 distinct songs, 60 complete
ratings including confidence. Pair 10 declared nonmusic; retain full
12 plus separate 11 music-only sensitivity. Genre/style, mood/energy,
timbre and directed next-track suitability are separate objectives.
Descriptive leaders differ by target. Do not select or train a
General or Personal winner on these inspected pairs. Symmetric
similarity cannot acquire direction merely from a directed rating.

22 October: General-first is mandatory; Personal optional and additive.
29 October: explicit three independent work packages, WP1 General,
WP2 Personal, WP3 Bliss teacher improvement. Personal blend 0–100%
only after compatible calibrated validated score semantics; otherwise
whole-query exact General fallback. WP2-P3 synthetic 288/96 grouped
triplets and P4 synthetic 192/48/48/96 four-way protocol qualify
diagonal/PSD learning, calibration, fallback and holdout behavior,
not real personalization. No actual user coefficients or quality
improvement.

Sources: [original pilot methodology](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/similarity-local-listening-pilot12-evaluation-2026-10-28.md);
[October pilot results](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e3-local12-real-human-pilot-results-20261030.md);
[sensitivity](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e3-local12-stability-real-results-20261030.md);
[binding blend contract](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/similarity-general-personal-blending-architecture.md);
[three-workstream decision](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/similarity-three-workstreams-strategy-20261029.md);
[P3](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp2-p3-fictional-grouped-metric-learning-20261030.md);
[P4](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp2-p4-fictional-calibration-validation-20261030.md).

## 4. WP3: first 100 songs, real grouping and teacher hypothesis

First same-key Bliss23/Genre87/Mood56 join with 3289 cross-correlations
and 253 Bliss internal correlations; 16 post-selected relationships
retain sign across 200 within-cohort resamples. No independent evidence
from post-selection. Genuine LMS artist/album/recording metadata
obtained via read-only copies after transport/quoting failures.
100 matched, 88 connected groups, 75 train /25 holdout, one missing
MBID conservatively grouped. Whole 100 previously explored; 25 are
group-disjoint within run but not untouched confirmation. Example
Mood Chroma12/class47 absolute Spearman .872461 train -> .581538 holdout.
Train-only fixed preprocessing, Ridge alpha10, PLS2 and PCA-CCA;
300 dependent holdout pairs.

| Teacher | Train-mean MAE | Ridge MAE | PLS MAE | Raw Bliss distance rho | Scaled Bliss rho | Ridge student rho |
|---|---:|---:|---:|---:|---:|---:|
| Genre | .020521206 | .019421774 | .019100153 | .557959 | .482853 | .569599 |
| Mood | .016937433 | .014728956 | .015288421 | .442049 | .406892 | .540662 |

Scaled Bliss alone worsens both teacher correlations. Mood Ridge
provides a hypothesis, not a human-quality winner. Frozen candidate
architecture, no published weights.

Sources: [complete join/grouping/stability chronology](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp3-consolidated-research-sqlite-20261029.md);
[grouped method](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/bliss-essentia-grouped-relationships-personal-evaluation-20261029.md);
[identity provenance](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/bliss-essentia-lyrion-existing-metadata-source-20261029.md);
[train-only models](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/bliss-essentia-teacher-models-train-only-learner-20261029.md);
[complete measured 100-song result](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp3-real-grouped-teacher-study-results-20261030.md).

## 5. R5/R6/R7: new 240-song cohort and negative retrieval evidence

R5 selected 240 previously unused songs, 15 per each of 16 Tempo/
centroid quartile bins, with exact recorded identity exclusion.
The optional 24-pair blind pilot was deferred, not rated. R6 froze
old-100-trained Mood Ridge and Genre PLS2 before native feature
analysis of all 240 new songs (Genre/Mood/Voice/1280D). R7 exactly
reproduced R6 and examined same 28680 dependent pairs, 300 paired
song-group bootstrap replicates, no rescan. R7 is post-hoc, not a
second independent confirmation. R6 MAE reductions 15.95% Mood
Ridge /12.31% Genre PLS; better reconstruction does not imply
better local retrieval.

| R7 representation | Mood teacher global rho | Genre teacher global rho | Mood top5 | Mood top10 | Mood top20 | Genre top5 | Genre top10 | Genre top20 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Raw Bliss | .387956 | .430849 | 6.25% | 11.92% | 19.85% | 7.92% | 12.21% | 19.69% |
| Mood Ridge | .439035 | .478136 | 8.58% | 12.29% | 20.92% | 5.67% | 11.79% | 20.38% |
| Genre PLS2 | not transcribed here | .441516 | 3.83% | 9.08% | 17.52% | 4.42% | 9.54% | 17.85% |

Mood Ridge +28 Mood top5 slots but -27 Genre top5 slots (1200
each). Genre PLS worsens all six teacher Top-k endpoints despite MAE
gain. Mood Ridge global differences have positive exploratory
song-group intervals; Genre PLS interval includes zero. Top-k
intervals unavailable. Native same-head cosine-vs-Euclidean scores
are circular teacher agreement, not independent human quality.
**Decision:** measure local neighborhood recovery and per-head
degradation, not global reconstruction alone.

Sources: [R5 selection](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp3-independent-cohort-validation-plan-20261030.md);
[deferred pilot](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp3-blind-student-validation-pilot-20261030.md);
[frozen R6 machine protocol](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/research/wp3-r6-full-teacher-evaluation-v1.json);
[R6 runbook](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp3-r6-native-240-essentia-protocol-20261030.md);
[R7 protocol](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp3-r7-post-r6-robustness-and-retrieval-20261030.md);
[complete R7 tables including unfavorable arms](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp3-r7-real-results-and-next-quality-gate-20261030.md).

## 6. October 30–December: repository boundaries and exact retrieval

Separate analyser (offline feature production), similarity research,
and Guidance (bounded runtime signal delivery). Generic host
integration remains a separate workstream. Preserve source/lockfile
and feature schema provenance and unvalidated experimental heads.
Do not infer musical superiority from native numerical parity,
read-only checks, bounded execution or licensing review.

Sources: [migration](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/essentia-similarity-cross-repository-migration-20261030.md);
[product boundary](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/lyrion-research-to-product-integration-decision-20261030.md);
[shadow](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/lyrion-rust-similarity-engine-shadow-first-slice-20261030.md);
[December consolidated baseline](../../docs/consolidated-similarity-baseline.md);
[exact retrieval protocol](../../docs/independent-exact-retrieval-research.md);
[composite retrieval](../../docs/composite-exact-retrieval.md).

## 7. December 10–11: candidate admission and ranking

Reused original 240 minus 3 Bliss Ignore =>237; ten deterministic
seed queries and 236 other candidates, seven complete baselines,
K20. Static all-ones Bliss. Mean Top20 overlap Bliss/head 21–25%,
within-head cosine/CC 96% Genre, 92% Mood. Complete ranking rho
Bliss/head .4722–.5357; G/M .7847–.8655. Thus related but
nonredundant channels, not independent votes. Candidate prefix
mean target recall D20/50/100/200 =
22.5833/48.5833/71.3333/98.6667%. At D50 hybrid recovers
97% Genre CC /94.5% Mood CC vs 47.5%/49.5% Bliss-only; at D20
hybrid loses Bliss targets; D100 hybrid recovered all targets on
this small universe. Equal nominal weights and different per-query
normalization produce different rankings. Preloaded Python vs
native fresh-process timings are not production speed comparison.
No new independent cohort, human relevance or full-library scaling
proof. **Decision:** retain independent, guidance and hybrid
admission options; fix cohort and budget for fair comparisons.

[Complete original report](data/hybrid-retrieval.json) and
[complete documented series](../../docs/independent-engine-benchmark-results-2026-12-11.md)
preserve all seven baselines, full ranking/fusion matrices,
four budgets x five strategies x seven targets, query distributions,
coverage and timing.

## 8. December 11: original human pilot replay

Five historical representations, four fixed global affine-cosine
equal-weight fusions, static Bliss. Ten methods score all 12 and
music11 pairs, no new votes or fit. Full 12 and music11 separate.
Music11 leaders: Mood CC genre .688558 and next-track .769463,
embedding timbre .765707, Mood+Embedding mood .454878.
Bliss .372194/.249449/.295721/.305874 in same four-objective order.
Only timbre and next-track leaders have nonoverlapping deletion
ranges vs Bliss, not independent confidence intervals. Fusions
not uniformly better than best constituent. Current Bliss
historical audio identity uncertified. **Decision:** no universal
fusion or personal fit from this small inspected pilot; external
same-recording human quality remains required.

[Complete original replay](data/human-pilot-replay.json) and
[method/result discussion](../../docs/quality-reference-asset-audit-2026-12-11.md)
retain all method/objective coverage, correlation and deletion
aggregates.

## 9. December 12–15: compact Guidance, separate engineering

Earlier two-anchor/200-candidate native smoke results established
199 available dual heads and geometry/confidence invariance, not
actual host parity. Full-library physical timing revealed Prepare
dominance. Warm/unspecified read vs sha256sum isolated CPU hashing
as candidate bottleneck, not native-only timing. Lossless projection
301387776 -> 95600640 bytes, complete consumer row/type parity.
12-session physical A/B: bitwise equal score/confidence and
~3.13x faster Prepare; one compact full SSH session 1556 ms.
Offline Perl publication, leases and compact actual HTTP staging
qualified in synthetic two-candidate test; large 401-candidate
HTTP 413 still open at recorded host pin. No change to full hash,
deadlines, production or generic host; no physical deadline proof.
[Original engineering reports and original technical sources](engineering-data/README.md).
This is not evidence that the underlying music metric is better.

## 10. December 15: from descriptive full-library correlations to learning

The exact component extractor and first fixed regularized two-head
triplet learner qualify grouped fictional data; no real fit.
[Component evaluation](../../docs/component-evaluation.md) and
[General/Personal roadmap](../../docs/general-personal-learning-roadmap.md).
External raw feature assets currently unavailable; full-library
association uses existing data, not substitute human labels.

65028/65136 compatible exact-key nonignored tracks; 108 missing both,
3289 Pearson coefficients. Mean absolute Genre .161264, Mood .242142;
first cross-matrix squared singular share 90.01905%. Covariance/CCA
replay exactly matches prior report, independent error 1.33e-15.
Bliss standardized PC1 41.31%, participation ratio 4.611; high
redundancy and unequal raw variances. Tempo weak marginal teacher
association but almost independent of other Bliss coordinates,
not proved irrelevant. Regularized combined CCA lambda .1 canonical
variate Pearson .9376/.7586/.7086/.6515/.5311. In-sample; not an
optimal rank or quality claim. Preserve all original arrays and
38 SVG figures in [the reproducible archive](../bliss-essentia-association/README.md).

**Resulting next gate:** group availability audit; prospective
group-disjoint retrieval against static Bliss, standardized and
covariance controls, diagonal teacher fitting, low-rank transforms,
baseline-preserving residual blend. Train-only scaling/fitting.
Do not choose rank or ridge from previously viewed in-sample CCA.
The whole present library was examined; subsequent within-library
group-disjoint evaluation is exploratory. Independent human quality
and calibration remain separate. [Full scientific discussion](../../docs/bliss-essentia-label-association.md).
The history explains current choices without claiming continuous
improvement or a selected production winner.
