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
