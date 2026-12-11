# Quality-reference asset audit and first reuse gate — 11 December 2026

Audit source: pinned [bliss-mood-poc research branch 34213e0](https://github.com/chrober/bliss-mood-poc/tree/34213e0086ac97d455ef71c60fa756be709c7160). Reviewed tracked source, historical operator reports and source-access diagnostics, not private workstation files or fresh audio. The December 11 237-track cohort remains descriptive only. No rights inference from public labels or code licenses.

## What is actually reusable?

| Asset | Evidence and limitations | Next gate |
|---|---|---|
| FMA | Catalog-screened 80 distinct-artist VALIDATION, genre P@5 Genre CC .3225, Embedding .2800; official TEST reserved; same-recording Bliss not verified, aggregates cannot regenerate new scores | Recover verified feature-level assets, freeze genre-specific protocol; never open TEST for exploratory tuning |
| DEAM | 240 VA proxy queries; Mood weighted Jaccard .288850, cosine .286785, CC .281344; embedding same-cohort replay blocked | Verify audio/feature source; retain separate mood endpoint |
| MTT | 293 decisive triplets from 346, 1,019 clips; Mood CC 193/293, Genre CC 191/293, embedding 182/293; all questions already examined, aggregate-only artifacts | Source gate 7/30 stress clips passed before transport failure; sibling cache unavailable at prior attempt; do not relaunch full download or infer present access |
| CCMSim | Published pinned 1,130 human pair labels and 11 third-party score columns; no our-model features; frozen clip split only 40 test pairs, artist grouping unverified | Public baseline context only; rights and same-recording features required |
| Local12 | Original sealed 5 cosine scores and 12 completed private ratings (24 distinct tracks); pair 10 nonmusic, 11 music; one listener, model-selected, not group-heldout | Replay already frozen global fusions and add static Bliss baseline using exact local identities, no new ratings |
| WP3 R6/R7 | 100-song grouped development then 240-song teacher study; Mood Ridge +.051079 teacher rank rho, modest Mood top5 gain and Genre top5 loss; no human target | Keep student candidate separate, no proxy optimization as quality proof |
| WP2 | Synthetic metric learning and calibration contracts only | Permissioned real preferences, group-distinct evaluation before learning |

Pinned evidence links: [external replay](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e1-verified-public-benchmark-evidence-20261030.md), [MTT source diagnostics](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e2-mtt-source-and-cache-diagnostics-20261030.md), [CCMSim split](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e5-ccmsim-clip-disjoint-split-feasibility-20261030.md), [CCMSim baselines](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e7-ccmsim-published-baselines-20261030.md), [Local12](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp1-e3-local12-stability-real-results-20261030.md), [R7](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp3-r7-real-results-and-next-quality-gate-20261030.md).

## Immediate experiment: original local pilot replay

The original evaluator and selection script establish the schema and raw cosine orientation: [evaluate_local_listening_pilot.py](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/scripts/evaluate_local_listening_pilot.py), [propose_local_embedding_ab_pilot.py](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/scripts/propose_local_embedding_ab_pilot.py). The four already frozen [global pairwise fusions](https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/scripts/global_pairwise_fusion.py) can be computed directly from the sealed raw scores (fixed affine mapping, equal mean, not query-local percentiles). No new embedding inference. Original five references plus four global fusions and static Bliss23 (negative squared distance, all weights one). Bliss is an additional baseline, NOT combined with the fusions: an appropriate globally comparable Bliss scale is not yet established. The replay uses the current supplied frozen Bliss snapshot; exact keys do not certify matching historical audio bytes or an unchanged 2026-10-21 snapshot.

Run `scripts/replay_local_human_pilot.py --ratings <original csv> --selection-audit <original audit json> --bliss-db <frozen db> --output <new private aggregate json>`. Historical launcher locates original inputs in `D:\LMS\bliss-mood-poc\benchmark-local-blinded-ab-pilot12-20261021`, files `listening-pairs.csv` and `selection-audit-private.json`. Existence not reverified on operator workstation. Verify 12 exact ordered pairs, 24 distinct keys, four complete ratings and confidence, five original scores, fixed nonmusic exclusion 10. UTF8/UTF16/CP1252 comma/semicolon/tab supported. No fuzzy matching or replacement; missing/ignored Bliss rows abstain, all rated pairs preserved. Report per-method observed coverage and same complete-case subset across all ten methods, separate full12/music11 Spearman and leave-one-out ranges, no score-level rows, original identities, human notes or hashes. No p-values, training, calibration, or selected winner. Correlation is on the pair ratings (not previous per-query retrieval). A directed suitability label does not make the symmetric scorer directional. Existing local pilot already influenced research; any improvement is exploratory. The original source reports are unchanged. Before claiming new results, require the operator's actual aggregate and compare original five results to historical rho values.

## Next quality gate

Use local replay as diagnostic while establishing availability of lawful exact external feature-level artifacts, not by opening FMA TEST or collecting new listening labels automatically. Keep Embedding1280 as distinct candidate given historical timbre lead; investigate global pair scores separately from query-local ranking fusion. Preserve WP1 General, WP2 Personal and WP3 teacher transfer as distinct goals. No user-library scan, audio download, active provider or main merge authorized. No new quality evidence until real replay.


## Actual local human-pilot replay — completed 11 December 2026

Operator's successful console run at 08f3328 and submitted aggregate human-pilot-replay.json agree. All ten methods scored all 12 original pairs (24 distinct exact keys), and the predeclared music-only subset of 11. No unavailable Bliss rows or undefined leave-one-out statistics. Available-method and matched-all-method summaries are identical. All input hashes unchanged; no fitting, production selection, new inference or queue mutation. CI 48747428783 completed successfully. The five historical model-by-objective correlations and leave-one-out bounds reproduce the October record to six decimal places. Bliss was newly scored from the supplied local snapshot, not verified historical same-audio bytes. No raw judgments, identities, paths or model scores published.

### Complete matched correlations

Each cell is full12 / music11 Spearman rho. Higher means greater rank agreement with that rating dimension, not percentage accuracy. Four global fusions retain the October affine-cosine equal-weight specification; Bliss negative squared distance uses 23 weights of one. No query-local scaling or Bliss/Essentia score fusion.

| Method | Genre/style | Mood/energy | Timbre | Next-track suitability |
|---|---:|---:|---:|---:|
| Bliss23 | .506336 / .372194 | .432397 / .249449 | .476715 / .295721 | .458549 / .305874 |
| Genre cosine | .459981 / .423370 | .007391 / -.088041 | .492345 / .501670 | .473106 / .434914 |
| Genre CC | .549125 / .497809 | .000000 / -.132061 | .476715 / .454144 | .524056 / .473148 |
| Mood cosine | .620440 / .590857 | .221742 / .161408 | .336045 / .264037 | .676905 / .673878 |
| Mood CC | .695321 / .688558 | .266091 / .220102 | .398565 / .348529 | .749691 / .769463 |
| Embedding1280 cosine | .588348 / .465242 | .495224 / .410857 | .816668 / .765707 | .633234 / .520941 |
| Genre+Mood | .663229 / .646687 | .247612 / .195646 | .539235 / .538636 | .720577 / .731229 |
| Genre+Embedding | .641835 / .618772 | .343700 / .322817 | .636923 / .670654 | .611398 / .587851 |
| Mood+Embedding | .556257 / .465242 | .502616 / .454878 | .726795 / .718181 | .662348 / .587851 |
| Genre+Mood+Embedding | .641835 / .618772 | .376962 / .366837 | .636923 / .670654 | .662348 / .654761 |

### Complete music11 leave-one-pair-out ranges

Each range is the min/max over the eleven same ten-pair subsets, not a confidence interval. A strictly positive gap between one method's minimum and another's maximum guarantees superiority on every single matched deletion within this pilot only. Overlap does not prove a tie, reversal, or superiority; aggregate lacks paired per-deletion differences.

| Method | Genre/style | Mood/energy | Timbre | Next-track suitability |
|---|---|---|---|---|
| Bliss23 | .268018–.723026 | .013401–.362045 | .067420–.469770 | .174557–.533939 |
| Genre cosine | .225110–.617065 | -.203240–.120605 | .299644–.582616 | .233550–.667424 |
| Genre CC | .325159–.710560 | -.255690–.060302 | .232224–.527781 | .285450–.711919 |
| Mood cosine | .450220–.741725 | .058186–.316789 | -.037456–.514510 | .557924–.788196 |
| Mood CC | .581534–.772890 | .073703–.386812 | .082402–.633817 | .687674–.877186 |
| Embedding1280 cosine | .281387–.710560 | .194307–.601253 | .674200–.829370 | .350325–.699206 |
| Genre+Mood | .525257–.741725 | -.020101–.349114 | .352082–.623741 | .635774–.832691 |
| Genre+Embedding | .487738–.785355 | .073703–.497811 | .539360–.774536 | .441149–.737344 |
| Mood+Embedding | .281387–.710560 | .254610–.652973 | .606780–.829370 | .441149–.781839 |
| Genre+Mood+Embedding | .487738–.785355 | .134005–.549532 | .539360–.774536 | .531974–.743701 |

### Interpretation and next gate

- Mood CC leads observed Genre/style (.688558) and next-track (.769463). Embedding leads timbre (.765707). Mood+Embedding leads Mood/energy (.454878), +.044020 vs embedding alone; overlapping deletion ranges do not establish robust improvement. No universal winner. Keep Genre CC because of its separate screened FMA genre evidence, Mood Jaccard because of DEAM, and static Bliss as an essential reference. This pilot does not score Jaccard or the Bliss-only teacher student.
- Against static Bliss, all four descriptive leaders are positive improvements on music11: +.316365 Genre, +.205429 Mood, +.469986 timbre, +.463590 next-track (differences rounded from unrounded values). Only timbre and next-track have strictly separated deletion ranges: embedding minimum .674200 vs Bliss maximum .469770 (gap .204430); Mood CC minimum .687674 vs Bliss maximum .533939 (gap .153735). Genre and Mood leader ranges overlap Bliss. These are sample robustness checks, not independent evidence that replacing the production mixer improves recommendations.
- Original timbre dominance of embedding over all four head-only scorers still holds; extends to Bliss and Genre+Mood, but **not** to all four newly tested fusions. The three embedding-containing fusions have overlapping ranges. No claim that embedding beats every competitor under every deletion.
- Bliss is sensitive to nonmusic exclusion: all four correlations decline (Genre -.134143, Mood -.182948, timbre -.180994, next-track -.152675). Keep both scopes; the music-only primary exclusion was declared in October, not selected from these results. Absolute differences across models cannot identify why a nonmusic pair affects their ranking.
- Fusion does not consistently improve the best constituent: Genre+Mood next-track .731229 < Mood CC .769463; Mood+Embedding timbre .718181 < Embedding .765707. Three-way equal mean is a compromise, not a validated better General Metric. Do not average four human dimensions into an arbitrary composite or fit new weights to these twelve pairs. Same-scale affine mapping does not equalize distributions.
- This remains one listener, deliberately selected pairs from model hypotheses, previously examined judgments, no independent artist/recording holdout or direction-aware transition model. The Bliss comparator is static unlearned geometry, not all production features, adaptive policies or historical audio identity. The stronger observed Essentia correlations do not prove general or personal metric superiority.
- Close this local replay milestone. Next prioritize an external same-recording, lawfully accessible human reference or recovery of already computed feature-level artifacts, preserving FMA TEST and avoiding repeated tuning on the 11 pairs. Freeze endpoint, group splits, coverage and score definitions before new evaluation; use paired group-aware uncertainty when enough independent groups exist. A globally defined Bliss normalization for future combined metrics needs separate development data, not this pilot. Personal learning remains optional and train/test separated. No new audio download, manual listening, deployment, active SPI signals or main merge from this milestone.
