# WP3: same-key library feature association (descriptive research)

The previous WP3 Ridge/PLS studies trained on 100 songs and evaluated
240 other tracks; global distance agreement did not consistently improve
local nearest neighbors. This new experiment is different: characterize
direct linear associations between each existing Bliss23 coordinate and
each Genre87/Mood56 class probability across the full matched existing
library. No learning or teacher target selection. Do not mix endpoints
with WP1 human judgments or WP2 personal preference.

Inputs: owner-closed, distinct local SQLite snapshots, existing Bliss
TracksV2 with exactly the static 23 columns and the analyser v3 sidecar.
Explicit genre/mood pins, preview and research opt-ins. Require original
metadata including exact ordered labels, preprocessing and aggregation.
No audio, analyser, NAS lookup, SSH, LMS or network. Exclude Ignore=1,
invalid Bliss values and missing/mismatched model/head/state rows; both
heads must have identical valid recorded audio SHA and positive file size.
This is a recorded-state check only, not current audio identity or
same historical audio as Bliss. Source attempt provenance not certified;
retired history not reintroduced. No fuzzy joins or silent pin selection.
All eligible keys counted, all matched dual-head rows included in one
common denominator (no per-label pairwise deletion). Source companion
files refused, closed snapshots assumed, both full hashes/stamps verified
before/after. Output exclusive new aggregate JSON; no track keys, raw
per-song features, paths or source audio; model labels and generation
hashes included. Keep local; review before sharing any aggregate.

One 23 x 87 and one 23 x 56 matrix, Pearson correlation of raw Bliss f32
coordinates (all weights 1) and decoded class probabilities on the same
matched cohort. Centered unit-L2 arrays, double precision, null for
constant columns. No statistical significance or independent sampling
claim: recordings, artists, albums and labels are correlated and
selection/missingness can bias this cohort. Pearson describes marginal
linear association, not causation, classification quality, a learned
distance, a recommendation or a universal metric. A strong individual
correlation does not establish a good multidimensional neighbor
geometry; next prospective group-disjoint teacher study must test
held-out retrieval and compare against static Bliss. No private fitted
coefficients or production changes. No dependency beyond Python stdlib.

CLI: scripts/bliss_essentia_label_association.py --bliss-db ABS
--feature-db ABS --genre-model-key PIN --moodtheme-model-key PIN
--output NEW_PRIVATE_JSON --closed-snapshots-opt-in --research-only-opt-in
[--experimental-preview-opt-in]. Run only on a workstation; memory
scales with at most 250000 Bliss keys and 166 double arrays for matched
rows; CPU O(n*23*143). Source size bound 2 GiB per database. Not a
real-time process. CI synthetic coverage/constant/positive/negative
correlation checks. Real library execution has not been performed.

External reference availability 2026-12-15: artifact listings for
historical MTT 39619708040, FMA 39625087310, DEAM 39579552118 and failed
MTT fusion 40881326086 returned no currently listed artifacts. Earlier
verified aggregate audit remains evidence; this is not proof local
feature files are absent or historical results invalid. MTT 7/30 source
stress gate remains the last documented access result. Do not repeat
large downloads or fit on aggregate counts. FMA TEST stays sealed.

## Physical library result and covariance/CCA follow-up (2026-12-15)

Operator aggregate PASS (report SHA-256
1d1dc3463ebbf0d83f44cd7bbd46afb5deb51f8ae6356384acb27c7fe25073b8).
65028/65136 nonignored exact-key matched tracks (99.8342%); 108 both
heads missing, zero invalid Bliss vectors, no conflicting stored head
state. All 3289 Pearson coefficients defined. 25.478 s workstation.
Mean absolute marginal r genre 0.161264, mood 0.242142; at least one
|r| >= .5 for 10/87 genre and 24/56 mood labels. SVD of the concatenated
23 x 143 cross-correlation matrix: squared singular-value shares
90.01905%, 5.41681%, 2.42212% for the first three axes. These are NOT
shares of feature variance, independent musical information, or
canonical correlations. Reported profiles are heavily aligned but
actual within-set covariance not available from the previous report.
Both model heads experimental, source/audio/catalog provenance
unverified, no artist-group witness. No raw private data or matrix
committed. CI 49615530778 passed on both platforms.

Next script bliss_essentia_covariance_cca.py reuses EXACT cohort code
and the earlier private PASS JSON. It refuses differing source digests,
metadata, matched counts, coverage or Pearson matrix (1e-10 tolerance).
Independent vectorized covariance also reproduces original cross
correlations. Sample covariance denominator n-1, Pearson with null
constant coordinates, correlation spectrum and participation ratio
(sum eigenvalues)^2 / sum squared eigenvalues, separate blocks Bliss,
Genre, Mood and combined Essentia. Tempo quantiles are stored f32
coordinates, not assumed BPM; frequent values suppressed below count
10. No new audio or tempo recomputation. No inference/p-values.

Descriptive regularized CCA on standardized nonconstant variables:
(Rxx+lambda I)^(-1/2) Rxy (Ryy+lambda I)^(-1/2), SVD with fixed ridge
arms .01/.1/1 for sensitivity (no winner selection). Report both
regularized singular values and unpenalized Pearson of fitted variates
on the same cohort, with top structure loadings (not projection weights).
Canonical sign fixed by largest absolute Bliss loading; near-degenerate
axes may rotate. This is an IN-SAMPLE fit, not a held-out experiment.
No trained metric parameters or per-song vectors exported. NumPy
2.3.5 pinned for CI / dedicated offline Python environment only; no
new native or target runtime dependency. Group-disjoint validation
requires separately verified artist/album/recording identities and
prospective frozen protocol; entire previously viewed library is
exploratory. No new quality or metric winner claim.

Next after report: inspect actual Bliss covariance and CCA redundancy,
then preflight identity grouping before comparing raw, standardized,
diagonal and low-rank teacher metrics on held-out retrieval cohorts.


## Actual covariance/CCA result (2026-12-15)

Operator aggregate PASS, schema bliss-essentia-covariance-cca-v1,
report SHA-256 086bfef3ed40b740f2e2f431f558a4b9a6e13afb1ac4ecd20ce95ab551b4857f.
Same 65028 matched tracks / 65136 nonignored, 108 missing both heads,
zero invalid Bliss vectors; exact replay of all 3289 cross-correlations
(max difference 0), independent vectorized difference 1.33e-15.
Source unchanged per report, 24.549 s, NumPy 2.5.4 (CI pins 2.3.5).
CI 49629118852 Windows and Linux passed. No source bytes or per-track
data committed. Both model heads remain experimental. No independent
audio/catalog/attempt provenance or grouping verified.

| Standardized correlation space | PC1 share | Participation ratio | PCs to >=90% |
|---|---:|---:|---:|
| Bliss23 | 41.31% | 4.611 | 8 |
| Genre87 | 18.78% | 12.237 | 26 |
| Mood56 | 33.75% | 5.842 | 12 |
| Combined143 | 21.96% | 10.801 | 29 |

Bliss raw covariance PC1 59.90%, participation ratio 2.599. For
unweighted squared Euclidean distance across independent draws from
the empirical cohort, expected coordinate shares are proportional to
sample variances: Chroma11 19.47%, MeanSpectralFlatness 13.53%,
Chroma12 10.40%, MeanSpectralRolloff 9.97%, Tempo 8.80%; sum 62.17%.
This is not a measurement of actual configured Bliss weights or
nearest-neighbor distances. Largest/smallest marginal variance ~70x.
Seven of 253 actual within-Bliss pairs have |r| >= .9, 14 >= .8.
Zcr/Rolloff .9714, Chroma11/12 .9661, Centroid/Flatness .9643,
Loudness mean/std .9305. Correlation condition number ~1336; naïve
full whitening risks amplifying low-variance directions.

Tempo: 64351 distinct f32 coordinates, 4460 negative (6.86%), no zeros,
15 exactly -1, min -1, median .239885, IQR .143804--.358046,
1st/99th percentiles -.105619/.725638. Maximum |r| with any other
Bliss coordinate .05311 (Chroma6). No evidence of constant/rounded
tempo collapse. Normalization/possible sentinel semantics must be
checked against actual analyser source before converting to BPM or
interpreting negatives. Keep tempo as baseline feature; test ablation
and teacher/residual blends rather than removing it based on weak
teacher association.

CCA in-sample canonical-variate Pearson, lambda .1:

| Teacher | C1 | C2 | C3 | C4 | C5 |
|---|---:|---:|---:|---:|---:|
| Genre | .9297 | .7087 | .6741 | .6125 | .5070 |
| Mood | .9128 | .6802 | .6012 | .6058 | .4557 |
| Combined | .9376 | .7586 | .7086 | .6515 | .5311 |

Combined regularized singular values first five .9184/.6991/.6521/
.5972/.4244. First four canonical-variate Pearson values at ridge
1.0 .9084/.6625/.6199/.6010; first seven at .01 exceed .5.
The regularized singular values and unpenalized Pearson must not be
conflated, nor are the latter monotonic in component index. At .1
first component accounts for 27.88% of sum squared regularized
singular values (not total variance explained). Descriptive CCA
supports multiple shared linear directions, not an optimal rank.
Combined structure loading interpretation at .1: C1 spectral/chroma
intensity vs nature/romantic/relaxing; C2 loudness/chroma and
motivational/postrock; C3 Chroma1/loudness/spectral variation and
cool/sexy/groovy/rnb versus classical; C4 spectral variability and
pop/love/classicrock vs experimental/darkambient. Axes can mix,
rotate, and change sign; these are not independently validated
musical latent factors. Raw marginal Mood correlations stronger than
Genre does not imply better CCA or retrieval; Genre dimensions differ.

## Next gate: teacher retrieval, not more full-library diagnostics

First perform an offline metadata/group availability audit, without
audio decoding or publishing identifiers. Reuse earlier grouping
infrastructure where possible. Exact same-key provenance boundary;
group by connected components of artist, album and recording identity,
with explicit missing/ambiguous handling, no silent singleton fallback.
Check feasible split, group-size concentration and eligible coverage.
The entire present library was examined descriptively: any subsequent
group-disjoint within-library evaluation is exploratory, NOT a pristine
external test. Preserve independent human quality references and
prospectively freeze all fit/validation/test choices.

Compare actual static Bliss baseline (inspect its configured distance
rather than assume weights), raw and standardized Euclidean controls,
regularized diagonal teacher fit, shrinkage covariance/Mahalanobis
control, low-rank learned teacher projection at predeclared ranks
2/4/8 and a residual full-space blend preserving acoustic information
not captured by teacher (including Tempo). Fit all scaling, covariance,
projection and weighting ONLY on training groups. Specify teacher
geometry explicitly (existing affine centered cosine per head is a
candidate; CCA uses across-track standardization and does NOT directly
optimize that teacher distance). No automatic choice of ridge or rank
from in-sample CCA. Measure paired query-level teacher top-k overlap,
rank fidelity and coverage under identical held-out candidates;
retain baseline and check degradation for weakly captured genres.
Calibration and human judgments are separate gates, no metric
publication or production claim. General/Personal metric learning
remains independent from Bliss teacher transfer. No Pi/analyser/host
changes. This section is a research plan, not implemented fitting
or validated retrieval.

## Reproducible research archive

The exact operator-approved original aggregate reports, SHA-256 checksums,
fully generated SVG gallery and dependency-free renderer are archived in
[research/bliss-essentia-association](../research/bliss-essentia-association/README.md).
See its scope and limits before interpreting the figures. Future studies
should retain original approved aggregate reports, immutable input hashes,
producing revisions, the rendering implementation, generated figures,
and explicit missing data/holdout limitations; never archive private
track-level inputs without separate operator authorization.
