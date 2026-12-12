# General-first metric learning: next research increment

This is a continuation, not a replacement, of the accepted
[General/Personal architecture](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/similarity-general-personal-blending-architecture.md)
and [three-workstream strategy](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/similarity-three-workstreams-strategy-20261029.md).
Retain independent WP1 General, WP2 Personal, WP3 Bliss teacher transfer.
The [WP2-P3](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp2-p3-fictional-grouped-metric-learning-20261030.md)
and [WP2-P4](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp2-p4-fictional-calibration-validation-20261030.md)
synthetic capacity, group separation, calibration and fallback studies
already passed in the research repository. Do not reproduce them as new
music evidence. No selected General Metric or certified personal model.

## Reusable computation and next data gate

MetricPlan now evaluates fixed exact Genre87/Mood56 geometry and weights.
Composite retrieval tests its entire eligible universe and contextual
mean. A training input should use **pair component costs**, not just
top-K scores or within-query ranks. The experimental [local offline pair
and triplet evaluator](component-evaluation.md) is the extraction implementation; qualify it in CI. It accepts an explicitly supplied set of exact
identities, fixed model pins and versioned metrics; preserves pair roles
and all missingness; generates private component cost rows and a separate
nonidentifying coverage report. Bind closed generation digest, exact
labels/profile/preprocessing, source provenance and evaluation manifest.
No source database writes or audio access without a separate task.
Do not invent embeddings from classifier outputs; direct 1280D embedding
support and lawful feature assets remain a separate representation gate.

First low-capacity candidate: a convex combination of two fixed component
costs, with scalar w in [0,1] and other weight 1-w. Fit on training-only
relative comparisons by regularized triplet logistic loss, shrinking toward
a fixed General prior (for General experiments the predeclared prior is an
experimental equal-weight reference). An odd-one-out vote constrains the
selected similar pair to be closer than BOTH other pairs; evaluate ties
as incorrect. Freeze objective, regularization, geometry candidates and
validation rules prospectively; don't choose them using test outcomes.
Keep untrained single-head and fixed equal-weight comparators on matched
coverage; report coverage on all required comparisons as well. Fit and
validate on grouped data, not random triplet rows. Higher-capacity
per-label diagonal/PSD low-rank transforms remain future experiments,
not appropriate defaults from a few observations.

## Source boundaries

Use [existing asset audit](quality-reference-asset-audit-2026-12-11.md)
rather than start another download/scan/listening exercise. Original
local12 has already been examined, is pairwise, one listener and
model-selected: exploratory replay only, not a fresh training or
held-out personal cohort. FMA validation genre, DEAM valence/arousal and
MTT human triplet endpoints remain distinct, not interchangeable labels.
FMA official TEST sealed; historical MTT audio transport incomplete;
CCMSim our-model feature assets unavailable. Verify actual recoverable
feature-level assets, rights, exact audio identities and grouped split
before fitting a real model; aggregates alone cannot regenerate pairs.
No new quality claims. No compulsory new listening. WP3 teacher ranks
are model evidence, never personal or human ground truth.

For any real learner use disjoint artist/album/recording/triplet-connected
components and separate training, calibration, validation and sealed
test partitions where required. Personal fitting additionally requires
one individual's permissioned relative judgments, repeated-question
consistency and user isolation. The General metric must work with zero
personal data. A learned model binds exact fingerprints, label order,
geometry versions, training/provenance and split identifiers, weights,
calibration identity and quality evidence. Persist private models separately
from immutable features, with explicit versioning and reset. No actual
user-specific coefficients in repository.

## Preserve operational semantics

General fusion is not personal blending. The eventual 0–100 percent
personal influence applies only when General and Personal have verified
common score semantics and independent quality/calibration gates, with
full requested-cohort compatibility. Otherwise use the exact General
scoring policy for the whole query, not per-candidate partial mixing.
No relation to existing Bliss learned_blend. Do not introduce a runtime
personal slider, select a production metric or design Lyrion discovery
here. Generic engine integration belongs to the separate agent.
