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
