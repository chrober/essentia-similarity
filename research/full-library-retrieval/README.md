# Full-library retrieval research (WP3)

## FLR-01 — physical library identity audit, 2026-12-16

Original aggregate: [flr-01.json](data/flr-01.json), SHA-256
b648da85a7ef9cface5ca971b610080fc294febf74d74ef14b8573bdefb6c13f.
Producer commit 7e5d7d1658d8fc5234e7ae3efbf672c549216827;
Windows and Linux CI run 49746006261 succeeded. Operator report
flr-01-identity-audit-20261216-131649-7c819f90.json.

65027/65028 matched tracks have verified artist/album identities
(99.9985%); 64196 valid recording MBIDs, 831 missing, one unresolved
snapshot key. Source digests match prior association, all four DB
bytes unchanged. Conservative graph 1112 groups, largest 26438
(40.66%), five largest 28384; optimistic known-recordings graph 1153
groups, largest 24802 (38.14%), five largest 26797. Unknown-recording
policy increases largest component by 1636; even optimistic graph has
a giant component. No evidence yet about which artists/albums cause it.
No audio or live freshness certification, no qualified split.

![FLR-01 component concentration](figures/flr-01-components.svg)

Regenerate with `node research/full-library-retrieval/generate_figures.mjs`;
`--check` verifies the original bytes and exact SVG regeneration in archive CI.
The original CRLF bytes are deliberately retained (`-text` Git attribute).

## FLR-02 — prospective split protocol v1

Use exact four frozen snapshots and replay all FLR-01 aggregate fields.
One unresolved key excluded, no guessed metadata. All verified tracks
retain artist/album/recording edges including one shared unknown
recording group. Additionally connect identical LMS track IDs and
identical stored dual-head audio SHA-256. These are stored witnesses,
not new audio verification. Omitted unresolved metadata may hide edges.
No use of feature scores or rankings for assignment.

Fixed 60/10/15/15 train/calibration/validation/test targets, seed
20261216. Largest group assigned to train, remaining groups sorted
descending size, ties by SHA-256(seed + "|" + smallest exact key) then
smallest key. Allocate whole groups to largest outstanding absolute
target, ties by fixed partition order. Refuse qualification if any
partition differs by >2 percentage points or has <20 components.
No random song fallback, no tuning the split from retrieval outcomes.
Check all typed identity edges stay in one partition and component.
Output aggregate counts plus SHA-256 of private manifest on success;
private exact keys/partitions/group ordinals never enter Git or upload.
No learning yet. Use private directory outside Git with restricted ACLs.

For retrieval: fit scaling and weights only on train; calibration only
on calibration; validation for predeclared candidate selection; test
scored once on frozen choices with seeds AND candidate universe drawn
from test only. Report macro per-query and group-level results, and
coverage on all required comparisons. Giant-component tracks are
training-only in this protocol; generalization to that component is not
measured. A separate preregistered reverse holdout is a future stress
experiment, not a basis for choosing this primary split. Full library
was previously explored; no pristine external holdout or human-quality
claim. Teacher geometry and metric hyperparameters still need a separate
prospective protocol before fitting. FLR-02 qualifies grouping only.

## FLR-02 — measured split (2026-12-16)

[Original aggregate](data/flr-02.json), SHA-256
5691b532d14de7d390486379f26d17cca36ba498d3541e7c16c7b9a2728a9fb3.
Producer 6ae034a14984f449041488b1c3f561fbfbc2dc06, CI
49814563935 and 49814564274 passed. Exact FLR-01 replay; all four
sources unchanged. 65027 tracks, 1112 groups, one excluded key.
Train 39016/287 groups; calibration 6503/264; validation 9754/280;
test 9754/281. Largest component 26438 train only. Additional LMS and
stored audio hash edges do not merge any previous conservative component.
No known identity edge crosses partitions. Manifest SHA-256 is bound
in the aggregate; manifest stays private. No independent audio/current
catalog certification or untouched external test.

![FLR-02 split](figures/flr-02-partitions.svg)

## FLR-03 — frozen validation baseline protocol v1

Compare unit-coordinate raw Bliss squared Euclidean against Bliss
standardized with TRAIN-only population mean/std (ddof=0, refuse
constant coordinates). The unit-weight geometry is a static reference,
not the user's actual mixer settings; f32 stored coordinates, f64
distance accumulation, not bit-identical native KD-tree. No teacher fit.
Teacher references are the existing affine centered cosine per head
and equal mean of the two costs: (1-clipped cosine)/2, per-track label
centering, per-head variance >1e-10 and squared norm >1e-12 as native.
No claim of bitwise parity. All eligible validation queries, exhaustive
candidate retrieval within validation, self excluded; separate secondary
scope excludes the entire query identity component. Compare all ten
method pairs at K=10/20/50; report query-macro and equal-component-macro
overlap and same-group neighbor fraction. Only common nondegenerate
dual-head rows; coverage denominators include all requested queries
and groups, no missing-value imputation. Refuse insufficient common
coverage for a scope rather than invent results. Stable ties by exact
key ordinal; batched f64 distances, no ANN. No calibration or test
feature rows queried (full source file hashing for provenance only).
No teacher or production winner selection; no human quality claim.

Bind all four frozen source digests, exact model pins and ordered
labels, FLR-02 aggregate and private manifest SHA-256. No new audio,
NAS, Pi or LMS calls. Local NumPy research environment only (existing
Python 3.15 / NumPy 2.5.4 from CCA; CI Python 3.12 / NumPy 2.3.5).
New aggregate only; no per-track vectors, keys or ranking rows.
Future diagonal/low-rank training and test execution need separate
prospective protocols. No metric tuning on test.

## FLR-03 — measured baseline results, 2026-12-16

[Original report](data/flr-03.json), SHA-256
6cd3ccd7b1efd74d72ce075c54d5f1b74c3a073e0db3b1e2be5a6f4abed72142.
Producer b7e2f54b19aa090668bd232597731710831d001b; CI 49829878892
and 49829878775 passed. Report 12114 bytes, exact Git blob
53baf848ea31570e7d23d451a9cb43fcbdd577f0. Python 3.15.0 / NumPy
2.5.4, isolated environment, 33.37 s. All 9754 validation queries and
280 groups valid in both scopes. All four source digests and frozen
manifest matched, source bytes unchanged, no calibration or test
feature rows read. No fitting except train-only Bliss standardization.

![FLR-03 baseline overlap](figures/flr-03-baseline-overlap.svg)

Combined teacher, query-macro percentages (raw / standardized):
all tracks K10 5.1804 / 5.8161; K20 5.1461 / 5.7366;
K50 5.9867 / 6.4271. Other groups K10 1.4404 / 1.4445;
K20 2.2176 / 2.2427; K50 3.8589 / 3.9135.
Cross-group improvement is very small. Group-macro shows a small
positive difference too. Same-component neighbors at K20: raw
12.50%, standardized 14.06%, genre 25.89%, mood 23.58%, combined
28.71%. Removal of components is a strong stress condition, not
a pure duplicate/artist filter. Genre/mood agreement K20 is
20.22% all vs 15.12% other groups; combined overlaps more with mood
than genre, despite equal nominal head weights. Raw/standardized
mutual overlap K20 48.33% all / 47.01% other groups. Standardization
substantially changes Bliss retrieval without meaningful cross-group
teacher gain. These are descriptive validation results, not tests of
significance, not human quality. Static reference is not deployed
configured Bliss. The test partition remains unscored.

## FLR-04 — prospective diagonal ranking protocol v1

Primary endpoint: validation other-identity-groups equal-component-macro
Top20 overlap with the equal-head teacher; report all FLR-03 endpoints
including both scopes, query macro, single heads and preservation of
original Bliss neighborhoods. No selection on test; compare both arms
and retain negative results. No significance inference yet. This
protocol is informed by the measured FLR-03 validation, so validation
is not an independent confirmatory set. Actual mixer config remains
a separate baseline; no production metric or human quality claim.

Train only: fit population standardization of all 23 Bliss coordinates
on frozen train. Center and normalize each stored teacher head as FLR-03;
use only valid dual-head candidates from OTHER identity components.
For each eligible train group of size n, sample min(n,512,max(8,ceil(2 sqrt(n))))
anchors without replacement using NumPy default_rng (seed 20261216).
Exact candidate pool and tie break by key ordinal. Mine top20 teacher
positives, 20 nearest standardized Bliss negatives outside teacher
top100 and strictly worse than the worst positive, plus 20 random
negatives from remaining eligible tracks outside this prefix and
strictly worse (seed 20261217). Pair positive rank with negative order;
40 triplets per anchor. Refuse insufficient negatives or a group
without valid anchors. Track arm weights each anchor proportional to
eligible group size / sampled group size. Group arm uses inverse sampled
group size. Equal hard/random weighting within anchor, total mass 1.
Both arms share samples, triplets, objective and regularization.

Squared distance d_w = sum_i w_i ((x_i-y_i)/sd_i)^2; w sums to 1,
each w >= .005. Loss weighted mean log(1+exp(-margin)) where margin
is negative minus positive squared distance, plus .1*23/2 squared L2
distance to uniform weights. Convex optimization by projected gradient
with Armijo backtracking, max 500 iterations, refuse projected-gradient
infinity residual >1e-8. Output 23 weights and raw coordinate multipliers
sqrt(w)/sd, train-only scaling, sampling/fit summaries and full
aggregate validation retrieval. No private song keys/triplets/rankings
exported. Equal-weight same geometry as B1. This is a local ranking
surrogate, not an optimizer of exact TopK itself.

Verify byte-exact FLR-03, all source/model/split/manifest bindings,
recompute all FLR-03 endpoints within 1e-10; refuse on mismatch.
Additional validation arms use same batched f64 reference retrieval.
Calibration and test feature rows still not read. No NAS/Pi, no new
audio, no third-party dependency beyond NumPy. Later low-rank and
blend experiments use separate frozen protocols. Preserve tempo;
positive floor is only relative to standardized space, not a guarantee
of perceptual tempo preservation.

### FLR-04 numerical solver correction (2026-12-16)

First operator attempt at 2a5c58eab062e8c6e8ebc887a3144305ecb9b9ce:
both CI workflows passed; exact manifest and Python/NumPy verified.
Mining completed (3702 anchors, 148080 triplets), then track-weighted
fit refused with optimizer_not_converged. No FLR-04 result or
validation evaluation was produced. Final residual was not logged,
so its size and precise cause on the physical library are unknown.

Replace first-order projected gradient descent with damped active-set
Newton on the identical lower-bounded simplex. Exact Hessian of
the same logistic objective plus regularizer; solve the strictly
convex quadratic model on feasible faces, release active constraints
with violated KKT multipliers; projected-gradient fallback if the
subproblem fails or direction is not descent. Armijo backtracking
with a roundoff guard requiring stationarity improvement when the
objective cannot resolve a decrease. Max 100 Newton iterations,
original projected-gradient tolerance 1e-8 unchanged. Refuse rather
than export a nonconverged model. Add aggregate failure diagnostics,
iteration count, solver identifier, fallback count and convex
first-order objective-gap upper bound on the same simplex. No change
to sampling, seed, triplets, weighting, floor, regularization,
objective, frozen split or validation endpoints. No new dependency.
New regression covers ill-conditioned data, active lower bounds,
independent simplex-vertex gap and finite-difference Hessian.
This is a numerical correction before validation results, not
selection of a different model after seeing validation metrics.

## FLR-04 — measured diagonal ranking results (2026-12-16)

[Original aggregate](data/flr-04.json), 28536 bytes, SHA-256
184ad29513f8cbd9deeb88ed26294f280a0fd3b9456ac3c5307326f7cc58a268,
Git blob 2dfea270a02dd3da52a7c604ed28549fd10bd21e.
Producer de32061129f7d0c3b230af0f98dfa26c71dcae25;
CI 49841023636 and 49841023438 passed. Runtime 52.286 s.
All 39016 training and 9754 validation tracks valid; 3702 anchors,
148080 triplets. Exact FLR-03 replay (zero error), all source
digests unchanged, no calibration/test feature rows read.
Track/group Newton iterations 3/4; residual 7.49e-10 / 6.94e-16,
objective gap bound 7.33e-10 / 6.38e-16, no fallback.

![FLR-04 learned weights and primary endpoint](figures/flr-04-diagonal.svg)

Primary cross-component group-macro Top20 overlap (%) with combined
teacher: static 1.934885, standardized 2.027631, D1 2.169406,
D2 2.121330. D1 +0.234521 percentage points (+12.12% relative)
vs static and +0.141775 pp vs standardized. Query-macro D1 2.448226%
(0.490 shared tracks per query out of 20). Both arms modestly improve
all K in both scopes. D1/D2 weight correlation 0.970924; both
give tempo the floor 0.005 (8 / 6 coordinates at floor).
Highest weights on Chroma11/12/6, spectral flatness, loudness and
centroid/rolloff. Training pair ordering accuracy remains below 0.5
(D1 .42145, D2 .41651), reflecting difficult sampled triplets;
not a random-retrieval baseline. D1 retains only 38.51% of static
cross-group top20 neighborhoods group-macro; D2 41.28%.
D1/D2 mutual overlap 81.24%. No statistical inference or proof of
human-quality gain. The small teacher gain and altered geometry
argue against replacing the original Bliss metric outright.
Actual configured mixer baseline and tempo semantics still open.

## FLR-05 — prospective local scatter metric protocol v1

The diagonal improvement is small, so compare a different, analytically
solvable local metric family including off-diagonal terms. Keep FLR-04
as a control; same frozen partition and mining algorithm, same training
standardization, samples and positive/negative deltas. Replay mining
summary and both old fitted objectives and order accuracies; historical
FLR-04 has no private pair digest, so this is not proof of byte-identical
triplets. Record a digest of current pair deltas, no individual data.
No reranking with teacher scores at inference.

For each FLR-04 weighting, compute weighted second moments P and N of
positive/negative standardized pair differences. Shrink each toward
its trace/d times identity by fixed 0.1. Solve min trace(L^T P L)
subject to L^T N L = I using whitening and a symmetric eigendecomposition;
choose the lowest generalized eigenvalue directions at fixed ranks
2, 4 and 8. Also include an axis-only rank-4 control (lowest P_ii/N_ii,
N-normalized axes) to isolate the value of rotations at that rank
within this objective. Normalize transforms to Frobenius norm 1,
which changes scale not rankings. Distances are ||(x-y)L||² on
standardized Bliss. Low rank is a pseudometric, not a strictly
positive-definite metric. Record full aggregate scatter matrices,
eigenvalues, rank-boundary gaps, transforms and PSD matrices.
Include unsupervised full-rank Mahalanobis control using inverse of
0.1-shrunk training covariance. No new dependency. Not the FLR-04
logistic loss; a different local scatter surrogate, so comparing
against FLR-04 does not isolate only off-diagonal terms. No iteration
or convergence tuning. Eigenbasis at exact degeneracies may vary
across numerical backends; do not claim bitwise cross-platform replay.

Same primary endpoint, all FLR-03/04 endpoints and all method pairs
on validation only. Refuse on FLR-04 baseline/diagonal score replay
error >1e-10. No calibration or test feature rows read. No final
selection or human quality claim. Subsequent blend must preserve
original Bliss information, especially tempo; do not adopt any
low-rank arm as production default based on proxy alone.

## FLR-06 — prospective blend calibration and selection (before FLR-05 results)

The raw static unit Bliss geometry is the preservation reference, not
yet the actual configured mixer. Evaluate two distinct families:
(1) teacher-transferred Bliss transforms, requiring only Bliss at
inference; (2) direct Bliss/Essentia hybrid, requiring both pinned
teacher heads at inference. The latter partly contains the reference
teacher itself; increased teacher overlap is not evidence of
successful transfer or human-quality improvement.

For every component use the mean squared distance over all unordered
distinct pairs of the 6503 frozen CALIBRATION tracks as its scale.
For a coordinate matrix X with n rows, compute exactly algebraically
s=2 sum_i ||X_i-mean(X)||^2/(n-1), without materializing n^2 pairs.
Equal track-pair weighting, no group conditioning. Use only TRAIN
scaling and frozen model transforms; no refit on calibration.
Require finite positive scales, complete common calibration coverage,
and record calibration counts and scales. This is a fixed mean-scale
convention (not a claim that the distance distributions or local
neighborhood scales match). Blend squared distances
(1-alpha) d_raw^2/s_raw + alpha d_component^2/s_component
for fixed alpha 0.25, 0.5, 0.75. Pure endpoints alpha 0 and 1 remain
reference controls. For learned transforms the raw matrix in
standardized space is diag(training_std^2); Cholesky gives a full-rank
23D Euclidean factor for alpha<1, even if the learned term is low rank.
For direct teacher, concatenate the per-track centered unit genre
and mood coordinates divided by sqrt(8); squared distance equals
equal-head cost. Concatenate the two scaled component embeddings
for the direct hybrid. No inference-time teacher access in the
transferred family, no implicit fallback for missing direct heads.

Planned component candidates: both FLR-04 diagonals, FLR-05
shrinkage Mahalanobis control, the best of six rotated scatter
arms, and best of two axis-only controls. Pure-arm selection
uses FLR-05 cross-component group-macro Top20 overlap with the
combined teacher, descending; exact ties by lexicographic method
name. Do not select by test results. Report all blend-grid points,
both scopes and both macro aggregations at K=10/20/50, including
teacher overlap and original Bliss neighborhood retention.
Use unchanged validation candidate universe and self/group filters.
For a possible FLR-07 shortlist, consider a preservation constraint
of at least 0.70 cross-component group-macro Top20 overlap with
static Bliss, plus strictly positive teacher improvement over static
Bliss on that endpoint. Choose highest teacher overlap within each
family subject to both conditions; exact ties prefer smaller alpha,
then lexicographic method name. No eligible arm is a valid negative
finding. Report the full tradeoff rather than only the shortlist.
The 0.70 constraint is a prospective engineering choice, not a
perceptually validated threshold. No production selection, no
significance claim. Preserve pure controls for final comparison.
Do not score the test partition until FLR-07's candidate set and
protocol have been frozen.

This commit implements only reusable numerical geometry, calibration
and deterministic pure-arm selection with synthetic tests. The
physical FLR-05 report has not yet been received; the FLR-06 CLI,
report binding and real calibration/validation evaluation remain
to be implemented after that report is archived. No calibration or
test rows accessed by this commit.

## FLR-05 — measured results (2026-12-16)

[Original aggregate](data/flr-05.json), 372748 bytes, SHA-256
f5711397092c70b424c0ee045459170f90b73c7de883d596fe2931dfdca271aa,
Git blob 126c411143a0a6fe8b1387d2ef9732f33ffb6a28.
Producer 65756c992181413209f22e76995f06a6ae34f159;
CI 49842441303 and 49842441320 passed. Runtime 103.65 s.
39016 training, 9754 validation, full common coverage; 3702 anchors,
148080 triplets; FLR-04 replay error zero. Source bytes unchanged,
calibration/test feature rows read zero. All nine matrices independently
checked against L L^T, trace 1, expected rank, PSD to roundoff
(max factor error 1.39e-17, min eigenvalue >= -1.35e-16).

![FLR-05 retrieval and retention](figures/flr-05-retrieval-retention.svg)

Primary cross-group group-macro Top20 percentages: static 1.934885,
standardized 2.027631, diagonal track 2.169406, diagonal group 2.121330,
Mahalanobis 1.9326; track scatter r2/r4/r8 1.0804/1.5377/1.8731,
group scatter 1.3041/1.7535/2.1968; axis track/group 1.1619/1.1946.
Best rotated arm scatter_group_r8 (+13.54% relative to static,
+1.26% relative to best diagonal, +0.0274 percentage points).
It loses to diagonal track on query macro (2.2991 vs 2.4482%).
Only 9.05% static Bliss retention at the primary K/scope/aggregation,
vs 38.51% for diagonal track. Mahalanobis no meaningful primary gain.
Small ranks are poor local retrieval proxies, despite favorable
training generalized scatter ratios. Group weighting outperforms
track weighting for all tested scatter ranks on primary endpoint.

**Correction to axis-control interpretation:** the axis-only arm
individually normalizes selected coordinate axes by sqrt(N_ii)
but does not satisfy full L^T N L = I when N has off-diagonals.
Max absolute residual before Frobenius normalization is 0.8630
(track) and 0.8612 (group). Thus this is a sparse diagonal
heuristic, not a constrained optimum comparable under the identical
joint objective; lower mean diagonal ratios do not beat the
generalized eigenvalue solution. Rankings remain valid empirical
comparisons, but cannot isolate a causal rotation advantage.
No change to the original report or retrospective reranking.
FLR-06 uses the predeclared selection rule: scatter_group_r8,
scatter_group_axis_r4. Retain the axis heuristic as explicitly
labeled comparison. No statistical inference or human quality claim.

### FLR-06 executable protocol

The pre-result calibration protocol above is now implemented. All
16 old methods and all 120 old pairs replay from the original FLR-05
report within 1e-10. The five Bliss-only components produce 15 blends;
direct hybrid produces three. All 34 methods are evaluated on the
same validation queries and candidate filters. For each new arm,
report overlaps with all five original FLR-03 references plus its
own pure component (if not already included); new-new pair overlaps
are not required. Same-group fractions for every method, both scopes
and both macro overlaps at all K. Use exact archived transforms,
without mining or fitting again. Read Bliss train only to verify
scaling; calibration/validation Bliss and teacher heads for scale
and retrieval. No training teacher or test feature reads. Direct
hybrid computed as calibrated cost sum using original teacher
matrices, equivalent to the embedding formula up to roundoff.
Bliss-only blends use 23D Cholesky factors. Provisional FLR-07
shortlist uses the documented threshold and tie rule; unsupervised
Mahalanobis is eligible in the Bliss-only family but explicitly
marked as not teacher-transferred. Direct hybrid is not evidence
of teacher transfer. No human-quality or production selection.

## FLR-06 — measured results (2026-12-16)

[Original aggregate](data/flr-06.json), 397567 bytes, SHA-256
8732cb510447f88c54ba14c59913f03f683bcdf430f746915a947ddf067f55a5; Git blob ffde1d327d9c3ae9fd3520785eb5d8f2832d649d. Producer f8bae1a2028b697d6895c8dc4afee35de7c85d07,
CI 49846361324 and 49846361146 passed. Runtime 123.882 s.
FLR-05 replay error zero; 6503 calibration tracks (264 components,
21141253 unordered pairs); 9754 validation queries (280 components),
34 methods and 225 pairs, full common coverage. All 15 Bliss-only
blend factors independently checked for rank 23. Test unscored.

![FLR-06 blend tradeoff](figures/flr-06-blend-tradeoff.svg)

Primary endpoint (cross-group group-macro Top20): static Bliss
1.934885% teacher agreement. Four of 18 blends qualify:
diagonal track a25 (2.029753%, retention 85.251813%),
track a50 (2.096600%, 71.687488%),
group a25 (2.010888%, 86.912846%),
group a50 (2.094040%, 74.317709%).
The rule selects track a50, +0.161714 percentage points (+8.36%
relative). The strongest Bliss-only unconstrained arm, scatter group
r8 a75 (2.429637%, 22.491937% retention), is ineligible.
All direct hybrids fail preservation: a25/a50/a75 teacher overlaps
10.889006/22.295663/40.592652%, retention 35.869157/19.709782/
10.001716%. Direct teacher inclusion is not transfer. No inference
of human-quality improvement; 70% is an engineering constraint,
not a perceptual threshold. Direct hybrids below a25 were not tested.

## FLR-07 — frozen test protocol (before test access)

Freeze the original FLR-06 report by SHA-256, its selected winner
blend_diagonal_track_weighted_a50 and all 16 pure controls from
FLR-05 (17 methods total). No direct hybrid qualifies; no additional
alpha tuning or replacement candidate. All pair overlaps (136),
K=10/20/50, both scopes, query and group macro, same-group fractions.
Use the same candidate universe semantics within the frozen test
partition only (9754 tracks), exact-key ordinal ties and exclusion
rules as validation. First replay FLR-06 entirely on its original
train/calibration/validation partition data; verify prior scores
within 1e-10, scales and factors within 1e-12, exact shortlist.
Do not mine or train again. Check the original winner factor against
the diagonal blend formula. Use the archived factors for test.
Recheck all four source snapshot digests before/after test.
Primary endpoint is whether the fixed winner retains >=70% static
Bliss cross-group group-macro Top20 and improves combined teacher
over static Bliss. A negative outcome is a valid result, not a
reason to modify the winner. PASS means completed evaluation,
not a positive scientific or production result. No test tuning,
no test-based selection, no human-quality claim, no external
independent test claim. All-library descriptive analysis preceded
this split, so this is internal group-separated holdout, not pristine
external validation. Exact configured deployed Bliss weights not
verified. Explicit frozen-test opt-in required; export aggregate only.

## FLR-07 — measured holdout results (2026-12-16)

[Original aggregate](data/flr-07.json), 128213 bytes, SHA-256
7e2b15bb309031d44785ab2173b9abd8c140529e6bdd461fc3cb40d204241a80; Git blob 18e373761daeb0da9e99359ad47431f4a842cde6. Producer 817526a87ad85cbf9abf5922867a9c4fc425edd3;
CI 49848046810 and 49848046688 passed. Runtime 185.424 s.
FLR-06 validation replay error exactly zero. All 9754 test tracks
and 281 components represented in both scopes. 17 methods, 136 pairs,
K=10/20/50; all cross-group same-group fractions zero. No test-based
selection, no refit, source snapshots unchanged.

![Frozen holdout results](figures/flr-07-holdout.svg)

| Primary cross-group group-macro Top20 | Validation | Test |
|---|---:|---:|
| Static Bliss teacher overlap | 1.934885% | 1.876447% |
| Frozen blend teacher overlap | 2.096600% | 2.114591% |
| Gain (percentage points) | 0.161714 | 0.238144 |
| Relative gain | 8.36% | 12.69% |
| Bliss retention | 71.687488% | 71.901449% |
| Both criteria met | yes | yes |

Secondary test K10: 1.172324% -> 1.277192%, retention 69.937206%;
K50: 3.547737% -> 3.821337%, retention 74.552294%. K10 narrowly
misses the 70% floor (which was defined only for K20). All-other-track
Top20 group macro: 4.734986% -> 5.587939%, retention 72.535800%.
Combined teacher Top20 overlap remains small: +0.04763 common neighbors
per query under group-macro averaging (not 12.69 percentage points).
Pure diagonal track test overlap 2.143913%, retention 38.668745%;
group 2.109338%, 41.399139%; Mahalanobis 1.776081%, 27.468111%;
scatter group r8 1.903297%, 8.834755%. Controls are descriptive, not
alternative candidates. No new selection based on test results.
The aggregate does not provide per-component paired deltas, so no
confidence interval or significance claim. Internal group-separated
holdout only, no human quality or production claim. Freeze this test
partition against future tuning; any further exploration on it is
post-hoc and needs independent confirmation.

## Transfer artifact — experimental coordinate weights

[Machine-readable research profile](data/experimental-bliss-coordinate-profile.json)
is derived solely from the already frozen FLR-06 factor and train
standard deviations, not FLR-07 scores. For original Bliss features
x,y, standardization cancels translation. If T=diag(t), then
squared distance = sum_i ((t_i / sigma_i) * (x_i-y_i))^2.
The profile contains both coordinate multipliers and squared
coefficients, plus an optional common max-normalization (exact
arithmetic rank invariant, absolute distances change). The generator
verifies the diagonal blend formula against FLR-04 within 1e-12.
Do not apply standardization twice or use squared coefficients as
coordinate multipliers. No Essentia inference required. The pinned
[bliss-mixer db.rs](https://github.com/chrober/bliss-mixer/blob/5f2430aae765521f71cb6cae47c90c7d3eff1fcc/src/db.rs#L30-L55)
and [tree.rs](https://github.com/chrober/bliss-mixer/blob/5f2430aae765521f71cb6cae47c90c7d3eff1fcc/src/tree.rs#L45-L55)
use f32 coordinate multiplication and SquaredEuclidean; SQL feature
order matches the 23 fields. This is a mathematical transfer artifact,
not an importable plugin preference or a native parity qualification.
No live preferences or deployment changed.

Next: (1) compare actual installed engine/weights and verify feature
order, numeric precision, candidate exclusions and index behavior;
(2) native shadow parity on synthetic and non-test tracks, including
tie boundaries, no silent fallback and unchanged default;
(3) separate blinded human A/B comparisons of disagreement cases on
new or reserved independent tracks with predeclared endpoints,
randomized order and group-aware analysis. Keep the independent
Essentia engine and General + Personal Metric objectives separate
from teacher-transfer claims. Direct hybrids with alpha below .25
remain exploratory; do not use FLR-07 for choosing them.

## Native transfer qualification — stage NQ-01 (2026-12-16)

Archive CI 49859911631: Linux passed, Windows failed only the exact
generated experimental profile JSON comparison. Likely Git automatic
line-ending conversion; set -text for this generated JSON, preserving
its canonical LF bytes. Original FLR reports and weights unchanged.
Requalification required; do not claim Windows success before CI.

Pinned reference mixer 5f2430aae765521f71cb6cae47c90c7d3eff1fcc
(version 0.11.5), Cargo.lock Kiddo 5.3.0 (manifest's 5.0.3 is
a semver requirement). Test workflow checks out the actual upstream
source, appends a test module only to its temporary main.rs and
does not modify db.rs, tree.rs, Cargo.toml or Cargo.lock. Uses the
same Rust 1.97.1 as upstream test workflow, --locked, Linux/Windows,
a single filtered test in a fresh process. No changes to either
upstream repository or deployed mixer.

Synthetic in-memory TracksV2 fixture with 512 pseudo-random rows,
one zero seed, 15 ties/near ties and an ignored duplicate. Checks
real db.load, get_raw_metrics, get_metrics and Tree.get_similars,
default unit weights before initialization, exact archived raw
multipliers, max-normalized multipliers, restored default. Verify
23-dimensional field order, ignored-row handling (NULL eligible),
f32 coordinate multiplication bitwise, top10/20/50 exact membership
when the independent f64 oracle has a separated boundary, and
mandatory/excluded membership outside the roundoff band otherwise.
Compare returned native squared distances with independently computed
f64 ideal and f64 sums of rounded f32 coordinates. Prospective
tolerance 2e-5*max(1,distance) for bounded synthetic coordinates;
this is a conservative engineering threshold, not a general error
proof. Print aggregate counts and max errors. Exact native tie
ordering is deliberately not assumed; self is included in this
raw tree contract. Do not equate this test with full mix/API parity,
candidate exclusion or absolute-distance normalization parity.
No private feature rows, audio, train/validation/test data or live
preferences read. Installed engine/weights and optional matrix,
adaptive or guidance path remain unverified. Profile metadata
continues to say native_retrieval_parity_verified=false until real
end-to-end scope is qualified. A future shadow pilot must use new
or reserved independent data; FLR-07 stays frozen.

NQ-01 test and workflow are implemented, CI pending. No musical
quality claim and no production default change.

### NQ-01 CI infrastructure correction

At eb51de24fbce4824153dd533dc7f62c6747c0a62, Research Archive
CI 49864504944 and Rust Core CI 49864505009 both passed on Windows
and Linux. The canonical profile line-ending fix is qualified.
Native CI 49864505106 failed on both operating systems before
compilation or test execution: a nested pinned-mixer checkout
was implicitly discovered as part of the parent Cargo workspace
("current package believes it's in a workspace when it's not").
This is an infrastructure failure, not an observed numerical or
retrieval failure. Use sibling checkouts research-source/ and
pinned-mixer/ in a manifest-free job root, verify that layout,
and preflight locked cargo metadata. Preserve the upstream
Cargo.toml, Cargo.lock, db.rs and tree.rs; the original Rust test,
fixture, profile, source revision, tolerances and dependencies
are unchanged. Require all four NATIVE_PROFILE output markers
and a one-passed-test summary in addition to cargo's success
exit code, so an empty filtered test run cannot qualify.
No library data or test partition access. Native qualification
remains pending until both new jobs pass.

### NQ-01 measured qualification

All three CI workflows at 974a6576bc52985cc4a4083881f371a6585ef58d succeeded:
archive 49866089337, Rust core 49866089368 and native profile
49866089482. [Extracted CI evidence](data/nq-01-native-ci.json)
preserves timestamped result lines (not full original logs), job IDs,
reference revision and profile blob. Both OS report identical metrics:
497 eligible rows, 72 queries, 216 top-K checks and 5760 returned
distances per configuration; four configurations and two OS give
1728 checks and 46080 distances. Max scaled ideal error 3.866600905e-7
vs fixed 2e-5. Default/restored: 125 strict / 91 ambiguous boundaries;
raw/normalized: 138 / 78. All checks passed. This qualifies the
synthetic native db/tree path only; no real-library or production
parity claim. Do not edit the frozen profile flags or weights.

## NQ-02 — installed process observation

Read-only first, following the Pi operations access/inventory skill.
Do not start or stop any service, modify preferences, run a mix,
open audio/library DBs or use holdout rows. Use the existing SSH
agent and strict host-key checking, recheck expected hostname. The
local Python runner uses stdin to execute a short Perl observer on
the Pi (no installed script or dependency installation). It observes
matching running bliss-mixer and bliss-mixer-lab process names only,
binary SHA256 and ELF machine, explicit 23 coordinate weights if
unambiguous, and presence of --matrix. Missing arguments are not
proof of installed defaults; binary hash is not source provenance.
Compare process starttime, command line and exe link before/after;
unreadable/changed processes are not reported as qualified. Resolve
preferences only from exactly one observed slimserver process with
an explicit absolute --prefsdir; read only allowlisted top-level
numeric scalars from plugin/blissmixer.prefs. Unknown/quoted or
structured preferences outside this narrow parser stay unknown.
Do not export complete argv, filesystem paths, server names,
credentials, library tracks, player state or matrix contents.
The output contains selected nonsecret numerical settings and
binary hashes; user reviews the aggregate before upload. Running
processes may be absent, unreadable, or not match recognized names;
a successful observation is not complete installed inventory.
Per-request adaptive/forest/learned/guidance behavior, loaded plugin
revision, binary build provenance and actual effective metrics
require separate confirmation. Source defaults 4/30/9/57 map to
unit multipliers in the inspected plugin; do not infer them from
missing preferences. NQ-02 is not a deployment step.

### NQ-02 first physical observation and source-layout fallback

Original aggregate [nq-02-first-observation.json](data/nq-02-first-observation.json)
SHA256 a1eb85db71e5212c00506ad0dba04162c8df017a54a0c6e67cf1ef6df43ad121,
Git blob e88fd3f2402db262d74bfa4628eb0c74ebc333e2.
Producer 30da6c1b7fe7ab19cc4099d43f4e802f80a6fb1d, all three
CI workflows passed (49894981296, 49894981173, 49894981226).
One Lyrion process, zero observed mixer processes, preferences
not discovered, one unreadable/changed process. No remote mutation
or audio/library DB opening reported. Observation successful but
incomplete; no effective configuration or installed version claim.

Both inspected Bliss plugins set STOP_MIXER=60*60 and stop the mixer
on their timer; absence can be normal but the report does not establish
why. Lyrion Slim/Utils/Prefs.pm parses prefsdir before falling back to
OSDetect::dirsFor('prefs'); Slim/Utils/OS/Unix.pm defaults to $Bin/prefs,
and pCP delegates this directory lookup. Version 2 observer adds the
source-layout candidate derived from the recognized server script
path, resolving relative paths via proc cwd when accessible.
Explicit absolute or relative prefsdir takes precedence; ambiguous
arguments refuse fallback. Only a single matching server is used.
Report discovery method, server.prefs existence, and existence of
the two known Lab matrix filename candidates, without opening matrix
contents. Disk preferences are not a live effective metric; a source
layout candidate is not proof of actual preference directory.
No probing of unrelated paths, no service starts, no playlist
generation. Retry the observation once. If no useful preferences or
processes are discovered, use verified Lyrion Information-page paths
or observe during a normal user-initiated run, rather than fabricate
a configuration. No FLR-07 access or selection changes.

### NQ-02B second physical observation — incomplete, stop guessing paths

[Original aggregate](data/nq-02b-observation.json), 542 bytes,
SHA-256 ab4adfe85c9860801d1e7c75106b90727c06437ca7bab8af08fd388faf4ba69b,
Git blob ae5c309de14ddde1c81a413a1ed87682a8d31023.
Producer 2e512498f56eda8a98efbebd6c85c4467ad02142, CI archive 49902374065, Rust 49902374126,
native 49902374102 all passed. OBSERVED, zero matching server/mixer
processes, one unreadable/changed process, unresolved preference
directory. False matrix-file flags and server_prefs_present=false
are not evidence of absence when directory discovery is unresolved.
No remote mutation or audio/library DB opening reported.
The reduction from one matched Lyrion process to zero may be due to
the narrower unique script-argument check or process state; no raw
argv was collected, so exact cause is unknown. Do not retry with
broader scans or assume a service outage. Request the actual
preferences and cache paths from the running Lyrion Information
page, then inspect only named preference and plugin files. Observe
a live mixer only during normal user-initiated activity if needed.
NQ-02 remains incomplete; NQ-01 synthetic qualification and FLR-07
holdout are unchanged. No deployment, restart, or test data access.

### NQ-02C — direct read-only Lyrion queries

Avoid additional process/path heuristics. The actual Lyrion source
chrober/slimserver f33560dbe47c2d3968ea2f3a96a19c1bae92537f,
Slim/Control/Request.pm and Queries.pm, registers version ? and
pref <namespace>:<key> ? as queries; pref with a new value is a
different command. Use slim.request via JSON-RPC with empty player
ID and only the eight allowlisted plugin.blissmixer numeric keys.
The local endpoint must be explicitly specified as a private IPv4
HTTP address with port. No redirects, proxies, authentication
attempts, port scan, or fallback probing; stop on HTTP/access
failure. Version query confirms a recognizable Lyrion response,
not cryptographic host identity. No credentials sent.
Two consecutive preference snapshots and version checks must agree;
not an atomic transaction. Missing/unparseable values remain null.
No default substitution. If all four positive group weights are
known, derive the 23 source-projected multipliers using the
inspected lms-blissmixer c8f4b5556e52f7099f56eedd053e765a9adea7ff
formula (4/30/9/57 denominators, group sizes 1/7/2/13).
This is not verification of deployed code, live mixer weights,
matrix use or per-request adaptive/forest behavior. No mutating
commands, filesystem scans, track data or test features. Query
requests may produce ordinary server logs; do not claim server
bytes unchanged. If authorization or endpoint fails, use the
Information page as previously documented; do not circumvent it.
Tests use a local mock HTTP server to verify exact query allowlist,
projection, redaction, invalid endpoint and changing snapshot.

### NQ-02C measured preference observation (2026-12-16)

[Original aggregate](data/nq-02c-preferences.json), 1316 bytes,
SHA-256 967053e026a9b5d17d5d05a28ed4dd0d7c763ef0d96daed4a4cb5c9ff2645fca,
Git blob 7b84bc809b65b0a99fa17fe5d1ed00887b0fdd6c.
Producer 02eec698936a1606594d67985de1ece149e20595; archive 49903658991, Rust 49903659040,
native 49903659222 all passed. Lyrion 9.1.1, two snapshots agree.
Group settings tempo/timbre/loudness/chroma 20/24/3/49 (not default
4/30/9/57); adaptive weights on, forest off, three seed tracks,
strict seed order on. Source-projected multipliers by group
5.2083333/0.8333333/0.3472222/0.8954678. Squared coefficient
mass shares 63.5984/11.3968/0.5653/24.4395 percent, NOT observed
distance shares. For equal raw coordinate differences, tempo
contribution is 39.0625 times one timbre feature, 225 times one
loudness feature. No mutation commands sent. Actual installed
plugin revision, binary, live adaptive geometry and matrix state
remain unverified. NQ-02 preference observation complete; runtime
qualification remains open. Static unit reference in FLR is not
the observed configuration. FLR-07 claims unchanged.

## NQ-03A — exploratory configured-static sensitivity

A distinct post-FLR-07 exploration, not a second holdout test or
native shadow evaluation. Do not access test feature rows or change
the frozen winner. Use the same train/calibration/validation snapshots,
verify the original report digests and frozen scales/feature order,
replay all shared FLR-06 pairs and same-group endpoints within 1e-10.
Evaluate original five controls, both original diagonals, frozen
FLR-06 winner, observed static projection, and three prospective
calibrated mixtures (10/25/50 percent frozen FLR-06 winner, rest
configured projection): 12 static geometries, 66 pairs, both scopes,
K10/20/50 and both macros. No refit. Use mean squared distinct
unordered calibration-pair distance per component, then mix
normalized squared costs. Report full raw multipliers and group
coefficient shares and actual calibration mean squared distance
shares from per-coordinate sample variances. Contributions are
global pair averages, not local or adaptive effects. Primary
descriptive endpoint cross-group group-macro K20 teacher overlap
and retention of both configured and unit static references.
No threshold-based selection, no new test score, no human-quality
claim. The grid was chosen after FLR-07 and is exploratory; any
future candidate needs new independent evaluation. Keep adaptive
weighting and true native runtime shadow work separate. No changes
to Bliss plugin or live settings; no further Pi inventory required
for this static study.

### NQ-03A measured results (2026-12-16)

[Original aggregate](data/nq-03a-static.json), 73813 bytes,
SHA-256 b855c832e4e587bfb4c4630481473468cb390a744341311f59f1453fa63b1586, Git blob 8c0566374db29f45ffbfe25151f13e96d99298b2.
Producer 1796f873c962f55a73b7161048b89c47c04c4803; archive 49904472894, Rust 49904472916 and
native 49904472773 all passed. Runtime 52.27 s. Full 9754 validation
queries/280 groups in both scopes, 66 pairs each, 27 archived
FLR-06 shared pairs replayed exactly per scope. Calibration 6503
tracks. Scale configured 2.214624751653935, frozen 0.9999999999999997.
No test feature reads, no model refit, source snapshots unchanged.
Independent arithmetic checks of all three blend multipliers and
linear calibration contribution mixtures passed.

![Configured static comparison](figures/nq-03a-static.svg)

| Method | Teacher Top20 (%) | Configured retention (%) | Tempo distance share (%) |
|---|---:|---:|---:|
| Configured static | 1.368896 | 100 | 77.934745 |
| 10% frozen | 1.503810 | 83.745765 | 70.604290 |
| 25% frozen | 1.637596 | 70.807917 | 59.608607 |
| 50% frozen | 1.788590 | 56.395647 | 41.282468 |
| Unit static | 1.934885 | 33.273644 | 8.786318 |
| Frozen FLR-06 | 2.096600 | 24.592108 | 4.630191 |

Relative gains vs configured: 9.86/19.63/30.66% for 10/25/50%.
25% adds 0.268700 percentage points, descriptively meets the old
K20 70% retention floor, but K10 retention is 67.571595%.
No new selection or holdout claim; 10% and 25% are useful contrasting
listening-pilot candidates only. Teacher overlap remains small.
Configured calibration distance shares tempo/timbre/loudness/chroma
77.9347/6.5354/0.1486/15.3813%; at 25% frozen 59.6086/13.0009/
1.9808/25.4097%. The 25% refers to the already blended FLR-06
component, not 25% direct Essentia or 25% pure learned diagonal.
No human-quality or effective adaptive-metric claim.

### NQ-03B boundary: adaptive and learned matrix semantics

Source inspection of lms-blissmixer-lab
fa650bd30fd53ab88913e8915ae9bed9136c3e0e, Plugin.pm
730-755, 945-974, 1644-1690, 3090-3135: static weights are passed
at process start, matrix auto-detected if present. Requests carry
adaptiveweights and learnedblend. Multiple-seed variance weighting
may mix with a learned matrix; single-seed adaptive mode uses the
learned matrix if present, else static. This is source behavior,
not evidence of installed version or active matrix. Strict seed
order and filters affect the actual request. Do not equate
learnedblend with the NQ-03A calibrated blend or replace an existing
personal matrix. Before any native shadow comparison, identify the
actual Lab/native revision and inspect variance, normalization,
matrix and fallback semantics. No changes to the integration repos
or live server. NQ-03A is complete; NQ-03B remains open. Next
research can proceed independently on General + Personal Metric
with a new blinded human evaluation, without blocking on deployed
runtime inventory or reusing FLR-07 for model selection.

## DH-01 — small-alpha direct hybrid (prospective exploratory protocol)

The NQ-03A archive CI 49905520212 and native CI 49905520315
passed; Rust CI 49905520270 was still running when inspected.
DH-01 is separate from teacher transfer, adaptive weighting and
runtime integration. Evaluate the 12 archived NQ-03A static
methods, eight new direct hybrids (unit and configured static
bases, each alpha .01/.025/.05/.10) and the original three FLR-06
unit direct hybrids (.25/.50/.75) as replay controls.
23 methods, 253 pairs, both scopes, K10/20/50 and both macros.
The named direct base generalization preserves the original
three-field tuple and its arithmetic. Each cost is
(1-alpha)*base_squared_cost/s_base + alpha*equal_head_cost/s_teacher.
Verify original calibration means on the 6503 calibration rows;
use exact archived scales after 1e-12 absolute replay. The
teacher uses both pinned centered unit heads; its equal-head
cost equals squared Euclidean distance in the concatenated
143D coordinates divided by sqrt(8). Direct hybrid therefore
requires both Bliss and Essentia at retrieval; no missing-head
fallback, no model fit. Keep common-coverage query filters.
Replay all 66 NQ-03A pairs and all shared FLR-06 pairs within
1e-10, including original direct hybrid controls; fail closed
on snapshot or report mismatch. Report teacher overlap, retention
against the corresponding base, both unit/configured retention
and separate genre/mood overlap. The teacher and heads are
part of the scoring function: these overlaps are descriptive,
not independent quality endpoints. Compare with the frozen
transferred metric and NQ-03A static blends via all pair results.
No candidate selection or new preservation threshold; examine
tradeoffs including the old 70% reference only descriptively.
Grid is exploratory, chosen after FLR-07. No test feature reads,
no independent validation, no human-quality claim, no deployment
or native/ adaptive simulation. Any future human-quality candidate
must be evaluated on new independent judgments with frozen design.

### DH-01 measured results (2026-12-16)

[Original aggregate](data/dh-01.json), 241425 bytes, SHA-256
176408cb5b3642e96ca39c6cee5840745163fd88d3a4af28e0564989437048f9, Git blob 92456a0fda4234f23b041d2983b64cbfed4d0697.
Producer 010be6398e7ee49729074f678e98ab0caaa9e9e7; archive 49906124053, Rust 49906124104,
native 49906124138 all passed. Runtime 88.06 s, NumPy 2.5.4.
Both scopes 9754 valid queries / 280 groups, 23 methods and 253
unique pairs. 66 NQ-03A and 42 shared FLR-06 pairs per scope
replayed with zero maximum error reported. Source unchanged,
no test feature reads, no refit or adaptive/native execution.
Calibration scales unit 0.7241471027173058, configured
2.214624751653935, teacher 0.2784679053459163.

![Small-alpha sensitivity](figures/dh-01-small-alpha.svg)

Cross-group group macro percentages:

| Method | Teacher K20 | Base retention K10 | K20 | K50 |
|---|---:|---:|---:|---:|
| direct_unit_bp100 | 2.275020 | 89.805507 | 91.800063 | 93.842538 |
| direct_unit_bp250 | 2.820891 | 79.087067 | 82.298206 | 86.188463 |
| direct_unit_bp500 | 3.695724 | 67.120901 | 71.117742 | 76.161165 |
| direct_unit_bp1000 | 5.495494 | 52.687167 | 56.948644 | 62.796660 |
| direct_configured_bp100 | 2.016845 | 78.875628 | 82.682046 | 87.716527 |
| direct_configured_bp250 | 2.925627 | 62.541342 | 67.751871 | 74.796213 |
| direct_configured_bp500 | 4.232664 | 48.615247 | 53.994271 | 61.922996 |
| direct_configured_bp1000 | 6.518582 | 35.225859 | 40.136437 | 47.871137 |
| direct_hybrid_a25 | 10.889006 | 31.984179 | 35.869157 | 41.662452 |
| direct_hybrid_a50 | 22.295663 | 16.768160 | 19.709782 | 24.303026 |
| direct_hybrid_a75 | 40.592652 | 8.008196 | 10.001716 | 13.252337 |

Unit 5% direct vs frozen FLR-06: 3.695724% vs 2.096600%
teacher overlap (+76.27% relative), retention 71.117742% vs
71.687488%. Unit 5% misses historical 70% retention at K10.
Configured 1% direct vs NQ-03A 10% frozen: 2.016845% vs
1.503810% teacher (+34.11% relative), retention 82.682046%
vs 83.745765%. Configured 2.5% misses 70% at K10 and K20.
Among measured new arms, unit 2.5% and configured 1% have
retention above 70% at all three K. This is a retrospective
descriptive criterion, not new independent selection.
Teacher is embedded in the scoring function, so gains are not
independent evidence of musical quality or superior learning.
Even 1% global calibrated cost may substantially reorder local
neighbors. Same-group query-macro K20 fraction (all-other scope)
unit 12.5015% -> 17.0679% at 5%; configured 7.9711% -> 9.6842%
at 1%; pure teacher 28.7139%. Cross-group gains remain, but
same-group effects and local distances deserve separate reporting.
No further alpha optimization using FLR-07. Independent human
judgments are the next quality gate; no production defaults chosen.

### HQ-01C: local quality-pilot feasibility

[Original report](data/hq-01c-feasibility.json) and
[reproducible figure](figures/hq-01c-feasibility.svg).
44 of 64 unique proposed comparisons are feasible with strict group
disjointness (132 distinct groups); 19 no feasible disjoint pair
found by the fixed greedy procedure, one identical list. No audio
or human judgments. See [HQ-01 protocol](../../docs/hq-01-quality-gate.md)
for full accounting, prospective balanced 40-trial proposal, and
explicit agreement requirement. Not a quality result.

### DS-03A: controlled hybrid trajectories

[Original aggregate](data/ds-03a-hybrid.json) and [adjacent-distance figure](figures/ds-03a-adjacent.svg). Eight complete reproducible common-selector trajectories, four native references, 66 comparisons. See [DS protocol](../../docs/dstm-simulation-research.md). One scenario, not human quality.
