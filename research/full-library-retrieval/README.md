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
