# DS — DSTM simulation and playlist-quality research

## Scope and separation

User-directed priority: simulated complete DSTM playlists with optional
later laptop-to-LMS player playback and overall playlist evaluation.
Defer HQ-01 individual A/B listening; the archive and external evaluator
remain intact. Work on the similarity research branch, not main, analyser,
integration repositories or the live server. No play, queue, preference,
plugin or service mutation during DS-01/02. No new audio analysis.
A simulation is not an independent musical-quality result. Keep General,
Personal and contextual adaptation distinct. FLR-07 stays sealed against
new metric selection.

## DS-01: pinned source audit

| Source | Revision | Relevant code |
|---|---|---|
| chrober/slimserver | f33560dbe47c2d3968ea2f3a96a19c1bae92537f | Slim/Plugin/DontStopTheMusic/Plugin.pm 242–359 |
| chrober/lms-blissmixer-lab | fa650bd30fd53ab88913e8915ae9bed9136c3e0e | BlissMixerLab/Plugin.pm 347–479, 1041–1107, 1613–2099, 2683–2902, 3008–3217 |
| chrober/bliss-mixer | bac57fb1bfb94bfb6a415e9938db22b00e74e7a3 | src/main.rs, src/api.rs, src/adaptive.rs, src/db.rs |

Lab Bin/SOURCE.md advertises native v0.11.9 and that exact mixer
commit. Source references are not verification of deployed versions.
Prior NQ-01 tested v0.11.5, not this newer revision.

Core DSTM uses streamingSongIndex, remaining = queue count - index - 1,
and refills when remaining < newtracks (fallback MIN_TRACKS_LEFT).
Avoid concurrent requests; reject radio tail/repeating stream. It
deduplicates URLs against the entire existing queue and within batch,
may delete old queue entries when maxPlaylistLength would be exceeded,
and may use randomplay fallback when provider returns no candidates.
Lab additionally guards stale callbacks, queue/library changes,
transfers and candidate-library enforcement.

Lab _getMixableProperties scans reverse entire queue, NOT played-only
history. Strict adaptive mode collects up to N valid seeds; duration
filtered seeds can fill shortfalls. Non-strict mode collects up to 2N
then shuffles down to N. _getPreviousTracks similarly scans reverse
queue. NQ-02C observed adaptive on, strict on, N=3, group weights
20/24/3/49; other settings/matrix/deployed binary remain unverified.

Lab _dstmMix computes candidate pool expansion, shuffle mode,
repeat-window inflation and previous fetch count based on guidance.
_getMixData sends count, tracks, previous, duration/BPM/genre/Christmas
filters, repeat rules, artist identity and candidate snapshots,
adaptiveweights, forest, learnedblend and genre groups. Native
/api/mix accepts this payload and json=1 returns [{file,sim}].
Lab performs URL/path conversion, candidate membership validation,
and optional final reranking via CandidateSelection, Last.fm,
ListenBrainz and local signals. Its debug _buildComparisonJson
and _fireComparisonQueue compare one-step alternate native requests,
not full branching trajectories; they do not carry all main-request
snapshot/selection semantics. Do not treat them as equivalent.

Native uses raw unweighted seed metrics for adaptive matrix selection;
a learned matrix can override single seed; variance/learned fallback
depends on availability. Static startup weights are not necessarily
the effective adaptive weights. Native shuffle uses thread_rng and
random artist track choice; no RNG seed in MixParams. No guarantee
of byte-reproducible live selection, even with identical inputs.
Native Christmas filter uses local month; freeze/disable calendar
dependent rules for a controlled run. Native DB uses Connection::open,
not read-only; a future subprocess must open a disposable private copy.
Native starts with address 0.0.0.0 by default; future isolated launch
must explicitly use 127.0.0.1, never --lms (callback writes into LMS),
never --upload. Pin binary hash and source, isolate temp directory,
check readiness, timeout and reap before deleting copies.

## DS-02A: queue kernel and native protocol boundary

scripts/dstm_simulation.py provides a pure state machine with pluggable
candidate callable. It performs no IO, never calls a live player,
does not start a mixer. All keys supplied by caller are prequalified.
Fixed strict reverse-tail seeds and previous list, threshold refill,
whole-queue deduplication including within returned batch, full request
batch even at terminal horizon, clip only appended terminal tracks.
Virtual index starts at zero; one refill per position; preserve all
queue entries. Stop on no new candidates, no random fallback.
Private in-memory trace and aggregate counters separated. Candidate
backend contract validates keys, bounds, catalogue membership. Native
JSON contract validates exact file/sim records and builds allowlisted
request with shuffle=0, no genre/Christmas/duration/BPM filters,
no forest, no optional snapshot paths, exact Bliss artist credit,
explicit adaptive/learned and repeat-window settings. It does NOT
implement those native rules itself. Values 3 seeds, history 100,
threshold 2, batch 5, target 50 are experimental defaults, not observed
live prefs. Actual threshold, history, filters, DSTM max length, matrix,
guidance and identity modes must be obtained separately. This models
one synchronous event per virtual track; not native/Lyrion parity,
no radio/duration seed filtering, URL translation, asynchronous timing,
queue pruning, random fallback, weighted selection or real playback.
Unshuffled native mode is a controlled reference, not actual Lab
when shuffle is enabled. No guarantee of tie ordering/reproducibility
until native repeats are observed. Source may have filtered-candidate
fallback; don't claim hard repeat guarantees beyond exact queue keys.

Five synthetic tests verify threshold and queue-tail logic (future
seeds included), full terminal batch, duplicates and no-new stop,
candidate validation and native JSON contract, and independent
trajectories from identical initial state. No real playlist generated.

## Next gates

DS-02B: isolated native process adapter on Windows/Linux with pinned
v0.11.9 binary/source, closed copied Bliss DB, explicit exact mapping,
native /api/ready and /api/mix requests, repeat-run qualification,
synthetic end-to-end before any real snapshot. Never connect to the
live mixer or write to LMS during generation. For installed reference
observe allowlisted prefs and matrix state separately; don't guess.
DS-03: same queue driver with frozen Bliss transfer, Essentia and direct
hybrid backends; distinguish common policy versus actual adaptive
native reference, match candidate coverage and filters, no fake
adaptive equivalence. Start with fixed full-library research snapshots
excluding sealed test feature rows, explicit candidate universe, no
reanalysis. Define scenarios and random seeds before comparisons.
DS-04: common reference metrics for adjacent distances (Bliss, genre,
mood, tempo), seed drift, diversity/coverage, repeat counts, failure
and timing. Report separate distributions, no arbitrary composite
or teacher-derived human-quality claim. Tempo is normalized Bliss
feature unless validated BPM metadata exists.
DS-05: paired scenario batches and reproducible private playlists,
aggregate-only reports. Allow repeat runs to measure nondeterminism.
DS-06: explicit separate LMS remote playback action from laptop,
resolve exact server/target player, verify URL mapping and entire
queue membership before change; inspect sync/master, shuffle, repeat
and DSTM status. No silent disruption of an existing queue, confirm
replacement and playback separately from generation; no implicit
restoration or preference changes. Capture errors, verify resulting
queue order. No remote command issued by DS-02A.
DS-07: local dashboard and optional blind playlist names, per-playlist
ratings and paired comparisons. No automatic telemetry or learning.
DS-08: permissioned playlist feedback, separate personal learner,
independent evaluation, exact General fallback. Playlist ratings
are not automatically pairwise training labels.

## DS-02B: native release-backed trajectory runner

DS-02A producer 92e409157d9d0c18466e7fc9c7b9fe40b7b23694:
Rust 49995462108, archive 49995462065, native profile 49995462210
all passed. Native v0.11.9 release API target is bac57fb1bfb94bfb6a415e9938db22b00e74e7a3.
Pin the Windows and Linux x86-64 published asset SHA256 values in
scripts/run_native_dstm.py. Separate CI downloads the exact asset
and runs the real HTTP API, not an emulated mixer. No native source
modification. Synthetic fixture 5200 tracks, 30-track horizon,
four arms twice in fresh processes; require complete and exact
queue replay, and variance-based debug header on every adaptive
refill. Synthetic weighted arm is a test vector, not FLR-06.
A failed or nondeterministic run is a qualification finding, not
something to hide with a new seed.

Real mode (after CI): exact FLR-02 manifest and frozen Bliss snapshot,
9754 validation-only rows; never pass original DB to native.
Create minimal disposable TracksV2 projection with original rowids,
exact keys, 23 numeric columns and required metadata. NULL genre
becomes empty string (native all-genres code unwraps NULL); count
normalizations. No original triggers, unrelated tables or test rows.
Use one group-uniform anchor and two unit-Bliss nearest tracks from
distinct identity groups, seeded 20261217, fixed across arms.
Four arms: unit static, frozen FLR-06 static multipliers, observed
configured static, configured adaptive without learned matrix.
Last is a variance-only native experiment, NOT actual deployed
Lab behavior. No guidance, shuffle, genre/duration/BPM/Christmas
filter, artist identity snapshot or personal matrix. Exact Bliss
credit repeat mode, repeat windows 8/8, history 100, threshold 2,
batch 5, strict tail 3, 50 track target; these are experiment
settings, not installed prefs. Native may relax metadata constraints
under fallback; only exact queue-key dedup is hard.

Each run launches verified binary with explicit loopback address,
OS-selected unused port (released before child bind; not a security
boundary against another local process), no --lms, --upload or
--matrix. Check readiness and child liveness, HTTP timeout and
response bounds, strict response contract. No proxy or remote
requests. Reap only owned child, then remove temporary projection;
verify per-process copy and canonical bytes unchanged and no
SQLite companion remains. Original snapshot and manifest checked
again at end. No stdout/stderr with private track identities.
Two fresh runs per arm; report exact trajectory replay or divergence,
refill counts, algorithm header counts and request timing. Debug
header proves an adaptive matrix was computed, not that no native
fallback occurred. Do not compare timing as production benchmark.
Real report may contain incomplete trajectories; no retries or
silent fallback. Optional explicitly named private playlist JSON
contains exact keys and stays on laptop, never upload. It is not
yet an LMS playlist: exact URL mapping and guarded player action
are separate future DS-06 work. No human quality claim.

CI .github/workflows/dstm-native.yml qualifies actual released binary
on synthetic data on Linux/Windows before any user run. No runtime
CI result at implementation time.

## DS-02B measured real trajectories (2026-12-17)

Original aggregate [ds-02b-native.json](../research/full-library-retrieval/data/ds-02b-native.json),
11581 bytes, SHA256 bdf78fe5237d789b04d7a2eb1df97240e50d13b290461733fd1e7bd7a2dafec6, Git blob 6a5a75e9653236a9532c4e75b5ecb2048ff795c3.
Producer 47fa61b0e6a5d5b71cb403179b3f9bcae0d995e5; all four workflows passed (native trajectory
50003373437, archive 50003373344, profile 50003373339, core 50003373435).
Native trajectory CI on Linux and Windows: 16/16 synthetic playlists,
96 requests, exact repeat on each platform. Real Windows run:
8/8 50-track trajectories, 80 native requests, zero discarded duplicates,
all exact queue replays, 20 variance-based adaptive headers, zero null
genre normalizations, all processes reaped, source bytes unchanged.
Mean request duration across the two runs per arm: unit 20.168 ms,
transfer 22.613 ms, configured 21.130 ms, adaptive 23.898 ms.
Max per arm: 38.735,42.239,39.205,45.174 ms. One known validation
scenario, not production benchmark or musical quality. No new audio,
test features, live player commands. Private lists remain local.

## DS-04A — first common-reference playlist diagnostics

Move this initial part of DS-04 before DS-03 to characterize the
existing native playlists. scripts/evaluate_native_playlists.py loads
the exact report, reconstructs the original initial seed selection
and frozen weights, checks private lists (schema, same seed prefix,
two identical repeats, 50 unique validation keys per arm, source
digests), and evaluates each unique trajectory once. The original
producer did not bind the private list bytes into its aggregate;
structural compatibility is NOT cryptographic proof of original
generation. The new report binds the supplied private file digest.
Read only selected union Essentia rows from the pinned closed
snapshot and verify both source files unchanged. All metrics share
the same geometry: unit Bliss squared distance, per-head centered
cosine cost (squared distance/4), absolute normalized tempo coordinate.
Adjacent distances include transition from last initial seed to first
generated track. Initial-seed drift averages distances to each of
the original three seeds. Report mean/median/p90/max and contiguous
generated blocks of 10/10/10/10/7 tracks, no per-track rows.
Count distinct normalized artist credits, album+album-artist
(or artist fallback), conservative split groups, missing credits,
max occurrences and repeat hits in previous 8 positions including
initial seeds. These metadata diagnostics are not an exact native
identity/fallback parity test. Report known generated duration and
six between-arm set/position overlap comparisons excluding seeds.
No aggregate quality score, ranking, or teacher-as-human claim.
No new generation, listening, LMS or personal metric training.
Next: DS-03 hybrid trajectories on identical scenario; DS-06 exact
LMS URL mapping and guarded playback. Private file remains local.

## DS-04A measured playlist diagnostics (2026-12-17)

[Original aggregate](../research/full-library-retrieval/data/ds-04a-diagnostics.json),
25738 bytes SHA256 edeec28f97ced2a9aebe8f32b1e1eabc70ed0c4eb6add75956d53959750de89e, Git blob 981f9ff4ba262daf55d4b74a0164372d35b6bb0c.
Producer b63e4f2f0d5c2f402d94106f6457d984a85a0042; all four workflows passed:
core 50009427736, archive 50009427746, native profile 50009427741,
native trajectory 50009427757. 160 unique tracks across four 50-track
queues, 157 generated unique tracks, exact shared 3 seeds. Block
weighted means and pair overlap/Jaccard arithmetic independently
verified; original private keys not available remotely.

![Seed drift](../research/full-library-retrieval/figures/ds-04a-seed-drift.svg)

| Arm | Adjacent Bliss | Genre | Mood | Tempo | Mean seed Bliss |
|---|---:|---:|---:|---:|---:|
| U | .095994 | .238309 | .230486 | .079593 | .382033 |
| T | .071785 | .252936 | .199711 | .096271 | .346138 |
| C | .106732 | .210132 | .207031 | .018861 | .508017 |
| Adaptive | .125425 | .206482 | .219573 | .155660 | .339991 |

T vs U adjacent Bliss -25.22%, mood -13.35%, genre +6.14%,
tempo +20.95%. Adaptive vs C tempo adjacent ~8.25x, mean Bliss
seed distance lower; adaptive is not the installed matrix/guidance
configuration. U/T shared 13/47; U/C 2/47; U/adaptive 6/47;
T/C 1/47; T/adaptive 9/47; C/adaptive 4/47.
First divergence position 5 U/T, position 4 others. This is not a
matched comparison with prior top20 retention on another protocol.
Artist credits 37/39/40/38, album credits 42/44/41/45, conservative
groups 34/35/38/34. Artist previous-8 repeat counts all zero;
C one album repeat, others zero, diagnostic credit definitions differ
from native; no proof of native filter error. One scenario; repeated
runs count once. No human-quality evidence or preferred arm selected.
 
## DS-03A: common exact selector and frozen hybrid trajectories

Use the identical DS-02B initial seeds, validation universe, queue
policy and horizon; retain original native four playlists as references.
For causal comparison of geometry, generate eight new arms under
ONE common offline selection rule: U/T/C/CT/H25/H50/CH/E, where
CT is configured + 10% frozen FLR-06, H25/H50 unit + 2.5/5% direct,
CH configured + 1% direct, E equal-head Essentia. Same frozen global
scales and multipliers, no alpha refit. Center each head, normalize,
concatenate divided by sqrt(8*s_teacher); other embeddings scaled by
frozen coordinate multipliers and calibration. Concatenate components
with sqrt(1-alpha), sqrt(alpha). Rank by squared centroid distance,
equivalent in rank to mean squared distance to the current seeds
in that fixed geometry. This is NOT native static multi-seed scoring.
Exact exhaustive float64, ordinal tie break, no random, no adaptive.
Strict sequential title/key exclusion over full queue and known
normalized artist/album credits over previous 8 positions, including
earlier selections in same refill; missing credits do not block
selection, no fallback, no album-artist various exception, no identity
snapshot. This differs from native candidate/filter/fallback rules.
Compare U/T/C under both selectors to expose selector confounding;
do not attribute native-vs-common differences solely to the metric.
Two deterministic runs per arm, no repeats counted as independent.
Require exact private native playlist SHA from DS04A and replay its
diagnostics (1e-10 tolerance), both closed snapshot digests verified.
No test feature rows, no audio, no LMS. Incomplete arms recorded,
no fixed-horizon quality comparison for them. Report all complete
pairwise overlaps and same common diagnostics, separate native and
common names. Private JSON bound into new report by digest; keep local.
No general quality claim, no production defaults. CI synthetic geometry,
filter, exact replay and archive tests. DS-06 playback remains separate.

## DS-03A measured hybrid trajectories (2026-12-17)

[Original aggregate](../research/full-library-retrieval/data/ds-03a-hybrid.json),
81681 bytes, SHA256 e884680408ad391b80a450729c68d2f8f01da6a7c5485e5adf3f211f90402886, Git blob 10a1606103ef522fde8c8c3a020f04bd9e126a68.
Producer fc33217e5b3977d0fcec16888f5ad5bae42a2235; all four workflows passed (core 50012277304,
archive 50012277640, native profile 50012277477, native trajectory 50012277782).
16/16 50-track trajectories, 160 refills, exact replay in each arm,
66 pairwise comparisons including the four native references.
Native DS04 diagnostics replay exactly (max error zero).
All source bytes unchanged, no test features, audio or player commands.
Common-selector playlist file SHA256 047b1dbc8bf7fd4818fc60d5d81655a779fe9a5bf48101581a8caf4ae5e55527;
private file remains local. Aggregate and block/pair accounting verified.

![Adjacent distances](../research/full-library-retrieval/figures/ds-03a-adjacent.svg)

| Method | Adjacent Bliss | Genre | Mood | Tempo | Artists | Albums |
|---|---:|---:|---:|---:|---:|---:|
| U | 0.066891 | 0.174033 | 0.147273 | 0.064432 | 35 | 42 |
| T | 0.073258 | 0.172381 | 0.159273 | 0.088126 | 37 | 43 |
| C | 0.100698 | 0.235402 | 0.221604 | 0.017411 | 38 | 43 |
| CT | 0.134188 | 0.200718 | 0.167690 | 0.023862 | 30 | 41 |
| H25 | 0.095615 | 0.158256 | 0.163674 | 0.057004 | 34 | 42 |
| H50 | 0.074628 | 0.147197 | 0.137942 | 0.067473 | 37 | 41 |
| CH | 0.109874 | 0.199170 | 0.166506 | 0.022699 | 37 | 42 |
| E | 0.714647 | 0.033360 | 0.046597 | 0.125638 | 28 | 34 |

H50 vs U: adjacent Bliss +11.57%, genre -15.42%, mood -6.34%,
tempo +4.72%; seed distance changes -9.02/-5.42/-6.57/-34.51%.
H25 seed Bliss/genre/mood -17.53/-17.35/-14.92%, but adjacent Bliss
+42.94%, mood +11.14%. CH vs C: adjacent genre -15.39%, mood -24.86%,
Bliss +9.11%, tempo +30.37% (absolute .022699). CT vs C adjacent
genre -14.73%, mood -24.33%, Bliss +33.26%; distinct artists 30 vs 38.
E vs U adjacent Bliss 10.684x, genre -80.83%, mood -68.36%, 28 vs 35
artist credits. No quality winner. All exact normalized artist and
album previous-8 repeat counts zero by common rule; conservative
groups can repeat (H50 seven). 
Selector confounding: same metric native/common overlap U 7/47,
T 9/47, C 1/47; all diverge at position 4. Under common selection
U/T 18/47, U/H25 16/47, U/H50 17/47, C/CH 22/47 (first divergence
position 10). Native T improved Bliss/mood vs native U; under common
selector T has higher Bliss/mood adjacent distances than U. Not a
contradiction: selection and seed trajectories differ. Do not rank
on one scenario or tune alpha. Average request time across repeat
means 1.82–1.90ms for 23D, 10.82–11.33ms for 166D, 8.90ms for 143D
on laptop, not comparable to native HTTP timing or Pi benchmark.

Prioritize DS-06 playback preparation for existing twelve playlists
before expanding DS-05 scenarios. User-directed optional playlist
listening, not isolated A/B trials. No live mutation until explicit
target and action, identity and order checks. Continue to hold FLR-07
sealed for metric selection.

## DS-06A: exact local mapping and read-only LMS preflight

Source audit pinned chrober/slimserver f33560dbe47c2d3968ea2f3a96a19c1bae92537f:
Slim/Control/Queries.pm playersQuery, titlesQuery, statusQuery, syncQuery,
prefQuery; Slim/Control/Commands.pm playlistcontrolCommand 1864–2168
and playlistXtracksCommand 1666–1814. playlistcontrol cmd:load with
comma-separated positive track_id explicitly restores input order
and starts playback through loadtracks/jump; it stops and clears old
queue BEFORE resolving tracks. Hence no blind call, no automatic retry,
explicit future confirmation and full live ID/URL verification required.
DSTM uses playerpref plugin.dontstopthemusic:provider; no provider
change in research preflight. Unknown state is a blocker.

scripts/prepare_dstm_playback.py binds both private playlist bytes to
DS04/DS03 aggregate hashes, exact frozen FLR manifest, identity/library
snapshot hashes; maps all twelve queues by exact database_file ->
positive LMS ID -> exact urlmd5, optional recording MBID and local
file URL. Refuse noninjective mapping, remote/non-audio and missing rows.
No path conversion/guessing. Source files read-only, unchanged.
Explicit RFC1918 IPv4/port direct HTTP JSON-RPC, no redirect/proxy,
bounded response, no mutating operation in this script. List connected
players locally (names/IDs not in report). Optional explicit player and
arm: read status, sync, DSTM provider, max playlist length; verify all
50 ordered track IDs and exact URLs via titles track_id tags:u, reject
scan. Check player state twice and report blockers including unknown
DSTM, sync, shuffle/repeat, restricted library and insufficient length.
Live verification is catalogue identity, not proof audio still readable.
No actual playback in DS-06A; later action must recheck and confirm,
verify full queue order afterward, report partial failure without retry
or automatic restoration. No remote commands sent by agent; user
runs local preflight. CI synthetic SQLite, allowlist, live-response and
player-state tests; deployed RPC contract remains to be tested.
