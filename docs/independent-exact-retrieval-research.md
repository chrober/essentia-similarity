# Independent exact candidate retrieval — first research prototype

This is a stacked research branch, not an engine SPI, host plugin or
production selection path. Its base is PR #3. It tests the future candidate
engine role independently from guidance, using the same read-only feature
store and profile geometry, without requiring Bliss feature rows or ranks.

## Scope and trust boundary

The trusted local operator supplies an explicit complete universe of eligible
exact sidecar track keys and an anchor. The input may be produced from a
frozen library catalog (or an offline evaluation manifest) independently of
Bliss retrieval. It is not permissible to reuse a Bliss shortlist and call
that full-library retrieval. The tool does not discover Lyrion membership,
evaluate virtual-library rules, verify current source bytes or claim that a
user-authored manifest is a real host admission proof. Do not query or change
a live player or playlist. A future host adapter must own all eligibility.

Run a single head and one of three initial full-profile metrics (cosine,
centered cosine, weighted Jaccard) at a time; no fusion or production metric
selection. Keep the same immutable feature snapshot, model fingerprint,
eligible universe and seeds when comparing methods. Missing/invalid features,
fingerprint mismatches and invalid geometry are counted and skipped in this
offline retrieval role; no false zero scores. A missing or unsuitable seed
returns no matches. This differs deliberately from the whole-pool ranking
requirement in the guidance shadow comparison.

## Local-only command

```powershell
cargo run --release -p essentia-similarity-shadow --bin essentia-exact-retrieval -- --request 'D:\Private\retrieval-request.json' --private-report 'D:\Private\retrieval-result.json'
```

The example paths are placeholders. Request (fictional data):

```json
{
  "schema": "essentia-exact-eligible-retrieval-v1",
  "mode": "offline_research",
  "private_retrieval_opt_in": true,
  "experimental_preview_opt_in": false,
  "feature_database": "D:/Private/features-v3.db",
  "anchor_track_file": "music/seed.flac",
  "model_id": "genre",
  "expected_model_key": "exact-genre-model-fingerprint",
  "metric": "affine_centered_cosine_v1",
  "top_k": 50,
  "eligible_track_files": ["music/a.flac", "music/b.flac"]
}
```

The feature DB and output paths must be absolute. The input is limited to
64 MiB, 250,000 unique eligible keys, and K=1..1000. The anchor must not
appear in the eligible list. The report contains eligible/scored counts,
unavailable reason counts, anchor status, model/metric, total retrieval time
(in milliseconds, excluding request read and report write), and the ordered
top-K scores with zero-based eligible-list ordinals. Equal scores prefer
earlier manifest ordinals, not Bliss rank. Results may contain fewer than K
items. Store input and output in a trusted, access-controlled local directory
outside Git, synchronization folders and CI artifacts. Files are created
exclusively (no overwrite); Unix mode 0600, Windows inherited ACL. No source
paths, raw feature vectors or song names are emitted to stdout/stderr.

## Algorithm and validation

The feature store visits exact keys in batches of at most 256 under one
read-only SQLite transaction, retaining only a batch of vectors at a time.
The pure Rust core keeps a worst-first heap of K results; selection is exact,
with O(N log K) heap work and O(K) retained neighbors (in addition to
request keys, decoding, SQLite caches and model data). No approximate index,
full-library vector cache, Bliss dependency or ONNX inference is introduced.
Per-row feature lookup and metadata decoding may dominate latency; the
algorithm is not an end-to-end Raspberry Pi performance claim.

Tests compare the heap against a full sort of 65,000 synthetic scores,
exercise a real SQLite-v3 fixture of 600 independently eligible tracks
across multiple batches, and verify exclusion of a perfect match outside
the universe, ties, missing/malformed/mismatched features, explicit opt-in,
unvalidated anchor handling and read-only safety.

## Next measured experiment

Use the same frozen catalog snapshot and actual Windows-derived Genre/Mood
vectors for both retrieval and Bliss. Select seeds prospectively, preserve
the same virtual library/exclusions and track identities, and measure:
coverage, query latency (cold and warm), memory, top-K agreement, and
Essentia-only discoveries. Compare against exhaustive sorting on a small
real cohort. Use release builds on Windows first; benchmark the actual target
ARM platform only with authorization and no live queue changes. Do not
fit fusion or calibration against these exploratory rankings, and do not
assume retrieved tracks are musically preferable without independent
reference/listening evidence. Evaluate approximate indexing only if measured
latency or memory warrants it. Generic engine discovery, multi-anchor and
directional route scoring, and active guidance remain later work.
