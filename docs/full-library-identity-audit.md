# WP3 full-library identity preflight

Reuse the verified October adapter contract from
[chrober/bliss-mood-poc](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/scripts/derive_lyrion_research_groups.py).
The 24–300 sample ceiling is not applicable to this audit. Reuse the
association cohort reader and exact source digests, pinned model metadata,
stored audio digest/state consistency and matched counts. This does not
certify current audio or analyser-attempt provenance. All four sources
must be closed standalone snapshots; no network or audio access.
Compare snapshot LMS ID and URLMD5 against library.db, local audio,
album existence, and all ARTIST/TRACKARTIST canonical keys; no path guesses.

Count components via union-find across artist roles, album and known
recording MBID. The conservative arm joins all unknown recording identities
into one shared group as in October. The observed-only arm is an optimistic
diagnostic, not permission to assume missing recordings are independent.
Missing/ambiguous artist or album rows are counted, excluded from the graph,
and may hide bridges. Neither arm certifies a split. Evaluate concentration,
coverage and possible stricter eligibility before freezing a split; no fit.
No private IDs, titles, paths, scores or group memberships in output.
Only review and share aggregate JSON. Source digests are retained locally
in that JSON for reproducibility. Freshness of LMS scan/root identity is
not independently certified; the two metadata snapshots must be
operator-supplied from a consistent catalog generation.

CLI (Python standard library): scripts/audit_full_library_identity.py
--bliss-db PATH --feature-db PATH --repeat-identity-db PATH
--lyrion-library-db PATH --association-report PATH --output NEW_JSON
--closed-snapshots-opt-in --research-only-opt-in.
Use the archived association.json or exact original report. No new audio,
no production changes. Whole library was previously explored; a later
grouped holdout is not an untouched external test.

Static Bliss reference verified against pinned mixer
[db.rs](https://github.com/chrober/bliss-mixer/blob/5f2430aae765521f71cb6cae47c90c7d3eff1fcc/src/db.rs)
and [tree.rs](https://github.com/chrober/bliss-mixer/blob/5f2430aae765521f71cb6cae47c90c7d3eff1fcc/src/tree.rs):
multiply each f32 coordinate by its weight, squared Euclidean KD-tree;
default weights one. Existing benchmark reproduces static geometry with
f64 accumulation, not bit-identical native tie handling. Operator's actual
configured weights/learned geometry and Tempo sentinel semantics remain open.
