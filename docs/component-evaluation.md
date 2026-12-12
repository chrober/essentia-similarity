# Offline pair/triplet component extraction (experimental v1)

`essentia-component-evaluation` reuses the pinned SQLite v3 reader and
the existing Rust profile geometries. It does not choose, fit, calibrate
or publish any metric. No Lyrion, audio, database writes or discovery.

Build: `cargo build -p essentia-similarity-shadow --bin essentia-component-evaluation`.

Run with `--request request.json --private-report <absolute-new-file>
--coverage-report <absolute-new-file>`. Both output files must be new.
Keep the request and private report local; the coverage report contains
only component names, counts, fixed reason codes and verification flags.
Small cohorts may still reveal sensitive aggregate information. On Unix
new reports use mode 0600; on Windows use a private directory with
appropriate ACLs. Never upload real component rows to CI or Git.

Request fields (unknown fields rejected):

- schema: essentia-component-evaluation-v1.
- private_evaluation_opt_in and closed_snapshot_opt_in: true.
- experimental_preview_opt_in: explicit boolean (false unless authorized).
- feature_database: absolute path to an immutable closed SQLite v3 copy.
- generation_sha256: lowercase SHA-256 of that copy, checked before and
  after the pinned read transaction; no WAL/SHM/journal companions.
  The caller must guarantee immutability, including no path replacement.
  Hash checks are not a lease or proof of historical audio identity.
- source_provenance: caller-supplied local provenance identifier.
  This is bound to the private request digest, not independently verified.
- evaluation_manifest_sha256: lowercase SHA-256 of the separately governed
  evaluation manifest (judgments, row mapping and split identifiers).
  The caller supplies this digest; the extractor binds it without opening
  the manifest. The downstream evaluator must verify actual manifest bytes
  and ordinal correspondence before training or evaluation.
- heads: map keyed by genre and/or moodtheme; each specifies model_key,
  exact ordered labels (87 or 56), preprocessing_version, aggregation
  and a nonempty list of distinct versioned metrics accepted by
  ProfileMetric::parse. No label reordering or inferred model pins.
- tracks: distinct exact case-sensitive database keys, max 10,000.
- comparisons: max 10,000 ordered objects, either
  {"kind":"pair","a":0,"b":1} or
  {"kind":"triplet","a":0,"b":1,"c":2}.
  Indices reference tracks. Distinct indices within each comparison;
  repeated comparison occurrences preserved. No ground-truth labels
  required or inferred. Keep judgments and split identifiers in the
  separately governed evaluation manifest indexed by comparison ordinal.

The private report binds exact request bytes, generation digest, source
provenance, evaluation manifest digest and head configurations. Rows preserve ordinal and role
(AB, AC, BC for a triplet); every component is 1 minus existing
profile_similarity. Null cost means unavailable, with separate left,
right and metric reason codes. No imputation, renormalization, ranking
or fabricated costs. The report omits track keys and raw vectors but is
still private. Coverage counts all requested edges per component,
available edges, complete comparisons per component and comparisons
complete across all components. Reason counts may overlap; for each
reason count an affected edge only once. Pair roles are symmetric
geometries, not directional transition evidence.

Input is limited to 32 MiB and 10,000 tracks/comparisons; lookups are
batched at 256 in one pinned snapshot. Decoded rows and output are held
in memory, so this is not a full-library all-pairs performance claim.
All geometries are experimental; an undefined sparse overlap remains
unavailable even when another metric is defined. The caller must verify
permission, provenance, independent labels, exact audio identities and
group separation before a real fit. Coverage is not quality evidence.

CI uses synthetic vectors in the actual pinned analyser DDL and
independent Python calculations, including missing heads, wrong pins,
wrong labels, case-sensitive identities, preview refusal, generation
digest mismatch and byte preservation. No real library data in CI.
