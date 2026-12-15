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
