# HQ-01 — independent musical-quality gate after DH-01

Status: proposed prospective protocol, no real judgments acquired, no
candidate production-qualified. This gate follows [DH-01](../research/full-library-retrieval/README.md)
and the [quality-reference asset audit](quality-reference-asset-audit-2026-12-11.md).
Do not conflate transfer, direct hybrid, personal learning, or native
runtime qualification. Do not reopen FLR-07, optimize alpha on its scores
or treat the Essentia model's own neighbors as human ground truth.

## Fixed descriptive candidate panel

The following arms are nominated for future evaluation using already
observed validation tradeoffs, not selected on independent judgments:

| ID | Frozen geometry | Purpose |
|---|---|---|
| U | bliss_static_unit | general Bliss reference |
| T | blend_diagonal_track_weighted_a50 | frozen FLR-06 Bliss-only transfer |
| H25 | direct_unit_bp250 | conservative direct hybrid (2.5% Essentia) |
| H50 | direct_unit_bp500 | more aggressive direct hybrid (5% Essentia) |
| E | equal_head_cost | Essentia reference, not ground truth |
| C | configured_static_projection | observed static configuration, not actual adaptive metric |
| CT | configured_plus_frozen_a10 | configured plus 10% frozen FLR-06 |
| CH | direct_configured_bp100 | configured plus 1% direct Essentia |

Freeze exact NQ-03A and DH-01 reports, scales, model pins and feature order
from the archive. No new alpha selection. Compare U/T/H25/H50/E for
general evidence; C/CT/CH for a permissioned local preference pilot.
The configured panel is user-specific and not a universal prior.
Teacher overlap may be reported as a descriptive diagnostic only.

## Gate A: reuse actual external human judgments first

Consult the existing asset audit rather than re-download or rescan music.
MTT has historical decisive triplet aggregates, not recoverable
same-cohort Bliss/Essentia component rows in the present archive.
CCMSim contains human pair judgments and third-party scores but lacks
our same-recording component rows. Verify lawful access, recording
identity, model pins, actual feature assets and annotation schema
before using either. A small successful source preflight is required
before any separately authorized audio acquisition. Do not imply
availability from published aggregate scores. FMA genre and DEAM
valence/arousal are separate proxy tasks, not substitutes for human
similarity; official FMA TEST remains sealed. Local12 already informed
development and is not fresh evidence.

For a qualified external odd-one-out dataset, score every edge using
the same frozen metrics; the judged closest pair must be strictly
closer than both alternatives (ties incorrect, absolute tolerance
1e-12 in calibrated costs). Report all-requested coverage, complete
matched-cohort accuracy, and per-method abstention. Preserve consensus
and ambiguity rules before scoring. Report grouped paired differences
and group-bootstrap uncertainty only with defensible group units;
if identity/annotation dependence is unresolved, report descriptive
results rather than falsely independent confidence intervals.
For human pair ratings, report rank correlation by annotated dimension
on common coverage, not an arbitrary combined score. Previously
examined judgments yield retrospective evidence only; a confirmatory
claim needs judgments and cohorts not used in development.

## Gate B: optional local blinded retrieval-preference pilot

Not required to advance engineering and not initiated automatically.
Requires explicit agreement to listen. Use independently collected
judgments, with new unseen track cohorts where available; if using
known validation tracks, call this a new-label exploratory pilot,
not a new track holdout. Never use FLR-07 tracks. Reuse existing
closed snapshots and exact keys; no reanalysis or server mutations.

Proposed feasibility design: 24 anchor trials per contrast, four
contrasts (U/H25, T/H50, C/CH, CT/CH), plus 8 independently randomized
repeats for response consistency. The counts are an engineering
burden choice, not a power calculation. Confirm burden and exact
design before gathering judgments. Draw anchor groups before
examining candidate differences, with at most one unique anchor
per conservative identity group across the panel. Match candidate
depth at K20: one candidate chosen from each method's exclusive
top-20 set (deterministic seeded selection, identical eligibility
and tie-breaking); record shared-list coverage and skipped anchors,
do not force a difference if sets are equal. Both candidate
groups must differ from the anchor and each other; no reuse of
track or identity group across unique trials if feasible, otherwise
report infeasibility and revise protocol before collecting labels.
This samples disagreements and does not estimate full-list win rate.
Randomize trial order and left/right assignment independently;
hide arm names, scores and method mapping until judgments are locked.
Keep original audio local and permit skipping unplayable/nonmusic
or undecidable examples. No automatic playlist creation.

Primary prompt: given the anchor, which candidate better matches
the listener's desired next-track experience? A/B/tie/unsure/skip;
this is contextual subjective suitability, not symmetric audio
similarity ground truth. Optional secondary genre, mood/energy,
timbre judgments must remain distinct. Report wins, losses, ties,
unsure/skips and denominators per contrast; conditional decisive
win share plus all-requested coverage, repeat consistency separately.
No replacement of skipped trials after seeing answers. A single
listener supports personal preference hypotheses only, not a
general-population claim. No automatic model fit on these judgments.
Private playlist identities, audio, responses and method map stay
local; export only explicitly reviewed nonidentifying aggregates.
Bind protocol, snapshot, sampled trial manifest and random seed
before listening. Preserve missingness and do not infer preferences
from ordinary playback history.

## Follow-on personal learning gate

If permissioned judgments exist, first consider the already qualified
low-capacity two-head learner's architecture, extended deliberately to
calibrated Bliss/Essentia component costs and anchor-relative pairs
rather than silently treating a directional A/B as odd-one-out.
Independent group-disjoint personal train/calibration/validation/test
data required; fit on train only, shrink toward frozen General prior,
verify calibration and exact General fallback. The feasibility pilot
is not sufficient to fit or certify a personal model. Use actual
measured component costs, not top-K rank or teacher pseudo-labels
as human judgments. Higher-capacity PSD models need more evidence.

No new listening interface, external acquisition or real evaluator
implemented by this document. Technical retrieval/coverage and
native shadow evaluation may continue independently, but are not
a substitute for the quality gate. No main or integration changes.
