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

## HQ-01A implementation: retrospective external evaluation

Rechecked historical MTT and CCMSim source evidence at 2026-12-16.
No new audio acquisition, source probe or workstation inventory was
performed. MTT's historical 7/30 stress result and expired/sibling
cache restrictions remain a data gate; CCMSim metadata and 11
third-party columns are not our feature rows. The original DH-01
producer all three CI workflows passed; archival workflow 49907271506
and native 49907270004 passed, Rust 49907269992 was cancelled (not a
test pass). The documentation-only HQ-01 commit triggered no CI.

Implemented scripts/evaluate_external_human_quality.py, a read-only
external evaluator of U/T/H25/H50/E only. Uses exact archived FLR-06,
DH-01 and association byte digests, exact feature order, model keys,
label order, preprocessing, aggregation and validation metadata.
U and E use frozen library calibration scales without fitting on the
external data; T uses the exact raw-coordinate multipliers derived
from the frozen standardized transform; hybrids use .025/.05.
These are ideal float64 pair costs from stored f32 Bliss coordinates,
not a native mixer execution. The original FLR snapshots are refused
by digest, but this cannot prove a different snapshot contains no
overlapping recordings. No test partition read or retraining.

Private manifest schema hq01-external-clip-manifest-v1, exactly:
schema, source (mtt or ccmsim), label_scope (retrospective_external),
rights_and_clip_provenance_attested (true),
bliss_extractor_compatibility_attested (true),
snapshots (bliss and essentia SHA256), tracks, comparisons.
Each track has clip_id, exact key, audio_sha256, bliss_audio_sha256
(the latter must equal the former; it is operator evidence, not a
verified Bliss DB field). Distinct clip IDs and keys; comparisons
refer to zero-based track indices. MTT comparison: a,b,c,
preferred_edge (ab/ac/bc or null for ambiguous).
CCMSim comparison: a,b,ratings with all three keys
overall_similarity, cultural_similarity, recommendation_level;
each number in [0,1] or null. No duplicate unordered comparisons;
source adapters must preserve the official vote/ambiguity rules and
original clip identity. Manifest validation is not itself proof of
annotation authenticity, rights, recording overlap or complete cohort.
The evaluator checks Essentia's recorded audio digest and both head
states against manifest; absent/degenerate/mismatched rows abstain.
Bliss provenance requires separate authenticated extractor evidence.
No fuzzy key matching or feature imputation.

Use only when the actual external closed database copies and
a source-verified private manifest exist. Pin manifest SHA256;
--external-retrospective-opt-in --closed-snapshots-opt-in are required.
CLI:
`python scripts/evaluate_external_human_quality.py --bliss-db <external.db>
--essentia-db <external-features.db> --manifest <private.json>
--manifest-sha256 <sha256> --output <new-private-aggregate.json>
--external-retrospective-opt-in --closed-snapshots-opt-in`
No real-data command is ready until assets and manifest are verified.
MTT outputs requested/decisive/ambiguous counts, per-method available
and common coverage and accuracy, common paired discordance vs U.
Preferred edge must beat both alternatives by >1e-12; ambiguous
judgments excluded from accuracy but counted. CCMSim outputs
midrank Spearman (negative costs vs labels) per objective, available
and common cohorts; undefined correlations null. No pooled objectives.
No group uncertainty or independent confirmatory claim. Outputs
aggregate-only including manifest digest; review locally before
sharing (small-cell disclosure still possible). Original DB hashes
and stat stamps checked before/after, no audio opening. Synthetic
test covers archive binding, exact costs, missing heads, mismatch,
matched endpoints, ties, duplicate refusal and no private identities.
No real evaluation or source adapters yet; no external model fit.

## HQ-01B measured asset inventory and HQ-01C feasibility correction

Original operator aggregate: [hq-01-assets.json](../research/full-library-retrieval/data/hq-01-assets.json),
3214 bytes including UTF-8 BOM and CRLF, SHA-256
1b7904062f23bc26adb3bee4985d6edc1c338bf86a80adf121b4e8e44111f68b,
Git blob 2b749b860448af79d3a798989c06c428caafa8e1.
All twelve exact file/location checks returned NotFound; cache metadata
query succeeded with zero entries for the exact key. No audio/database
opened or cache restored. Five relevant historical Actions runs had
empty artifact listings. No claim about arbitrary other paths, caches
or current publisher availability. External evaluation remains blocked
on real source assets; do not retry mass acquisition automatically.
HQ-01A producer 05d7c457492c911baad9273a337664fde8a7da55:
archive 49908427251, Rust 49908427118, native 49908427097 all passed.

The original optional local pilot proposal of 24 trials per four
contrasts needs 288 distinct identity groups if all three groups
per unique trial are disjoint, but known validation has only 280.
Supersede that burden proposal prospectively (no judgments collected)
with 16 trials per contrast, 64 unique trials, 192 groups minimum;
eight repeat judgments remain only a proposal. This is a feasibility
choice, not a power calculation. No change to contrast panel or alpha.
Implement aggregate-only scripts/assess_local_pilot_feasibility.py.
Use exact archived panel, frozen global scales, NQ-03A raw multipliers,
exact manifest and closed Bliss/Essentia digests. Only validation
feature rows loaded; no new fit, no FLR-07 feature read. Compute
mathematically equivalent f64 direct squared distances (not a
bitwise replay of batched Gram costs); exact-key ordinal tie break.
Reserve all 64 distinct anchor groups and draw anchors uniformly
within those groups before inspecting rankings. Process the four
balanced contrast assignments in a seeded randomized order. Rank
against full cross-group common validation universe, then sample
uniformly among feasible pairs from each exclusive top20 set, excluding
all reserved anchor groups and previously used candidate groups.
No replacement if a contrast cannot find a pair. This greedy algorithm
does not certify globally maximal assignment; failure is a feasibility
finding for this fixed procedure, not proof no assignment exists.
Report per-contrast counts, shared top20 overlap and strict group
disjointness only. No private trial list or judgments generated,
audio access, playlist, native adaptive behavior, model fit or new
quality claim. A real listening pilot still requires explicit agreement
and separate frozen private manifest, blinding and repeat randomization.

## HQ-01C measured feasibility (2026-12-16)

[Original aggregate](../research/full-library-retrieval/data/hq-01c-feasibility.json),
1657 bytes, SHA-256 995f52c0f3377c0cec34d0011d2ca9e9a1c9e86d0c5fc56ecee60749f8ad7dc3,
Git blob 59b81e21559e964848b2c32065eb4d3356029c61.
Producer d673078d2b961a55b37b878ee92c80250a4c273c; archive 49909761803, Rust 49909761338,
native 49909761216 all passed.

| Contrast | Requested | Feasible | Identical top20 | No disjoint pair | Shared top20 (%) |
|---|---:|---:|---:|---:|---:|
| U/H25 | 16 | 10 | 1 | 5 | 83.75 |
| T/H50 | 16 | 13 | 0 | 3 | 61.875 |
| C/CH | 16 | 10 | 0 | 6 | 83.125 |
| CT/CH | 16 | 11 | 0 | 5 | 81.25 |

44/64 feasible (68.75%), 132 distinct groups; 19 failed group
constraints and 1 identical list. No test feature rows, audio,
private trial manifest or human judgments; source bytes unchanged.
Counts and frozen report digests verified; not a real quality outcome.
The fixed greedy procedure is not a maximal matching; no retry with
alternative seeds and no relaxation of the group constraint.

### Optional reduced balanced listening pilot — proposal only

If the operator explicitly agrees to listen, use the existing fixed
seed and assignment algorithm; require exact replay of all HQ-01C
aggregate endpoints before any local manifest is written. Keep the
first ten feasible trials per contrast in the original seeded
processing order (no selection by labels, similarity gaps or identities).
This gives 40 unique trials / 120 distinct groups. Optionally select
two repeats per contrast independently before judgments, with newly
randomized order and A/B orientation; repeats intentionally reuse
those tracks and must be excluded from primary win counts. Thus 40
unique or 48 including repeats; not a statistical power calculation.
No optimization of candidate alphas or additional anchor sampling.
Separate blinded presentation from method map, private local-only
trial identities and judgments; lock the responses before unblinding.
Report contrast-level descriptive win/loss/tie/unsure/skip counts,
response coverage and repeat consistency. Feasible cases only;
no inference about all query tracks or independent listeners.
All decisions and exact seed for repeat/side/order randomization
must be frozen before listening. Real preparation/export and listening
require separate operator agreement; none performed here. Group
disjointness is not statistical independence of a single listener.
If declined, defer human-quality claims and continue engineering
with fixed metrics (e.g. direct-hybrid retrieval cost and candidate
recall on known validation only); do not substitute proxy scores
for human labels or reuse FLR-07 to optimize.

