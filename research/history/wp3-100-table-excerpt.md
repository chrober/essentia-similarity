# WP3 first grouped teacher study — original table rows

Source: https://github.com/chrober/bliss-mood-poc/blob/34213e0086ac97d455ef71c60fa756be709c7160/docs/wp3-real-grouped-teacher-study-results-20261030.md

Original document Git blob: `b8f07a495e131fdce2f6d7bc42c0c74a28194693`. This is a verbatim extraction of table rows, not the original JSON report. 100 previously explored songs, 75 train /25 group-heldout, 300 dependent pairs. Teacher output prediction is not human musical relevance. No private operational paths or row-level data retained.

| Check | Verified result |
| --- | ---: |
| Eligible Essentia Genre/Mood pairs | 100 |
| Exact-key Bliss23 / Essentia pairs | 100 |
| Source-model provenance rejections | 0 |
| Missing or invalid Bliss vectors | 0 |
| Missing or unverified LMS track IDs / URLMD5 | 0 |
| Missing artist credits / albums | 0 / 0 |
| Missing recording MBIDs | 1 |
| Verified source-grounded artist / album / recording groups | 100 songs |
| Connected artist+album+recording components | 88 |
| Group-disjoint training / holdout songs | 75 / 25 |
| Unique unordered holdout song pairs | 300 |
| Head | Bliss feature | Teacher class index | Train Spearman | Holdout Spearman |
| --- | --- | ---: | ---: | ---: |
| Genre87 | Chroma11 | 31 | -0.787767 | -0.406154 |
| Genre87 | Chroma13 | 49 | -0.766060 | -0.514615 |
| Genre87 | Chroma13 | 11 | -0.762788 | -0.433846 |
| Genre87 | Chroma13 | 55 | -0.754339 | -0.407692 |
| Genre87 | Chroma13 | 59 | +0.749332 | +0.603846 |
| MoodTheme56 | Chroma12 | 47 | -0.872461 | -0.581538 |
| MoodTheme56 | Chroma6 | 47 | -0.844637 | -0.529231 |
| MoodTheme56 | Chroma11 | 47 | -0.844410 | -0.554615 |
| MoodTheme56 | Chroma13 | 47 | -0.843642 | -0.591538 |
| MoodTheme56 | Chroma12 | 43 | -0.839118 | -0.536154 |
| Teacher head | Train-mean baseline MAE | Ridge MAE | PLS MAE | Best reduction vs baseline |
| --- | ---: | ---: | ---: | ---: |
| Genre87 | 0.020521206 | 0.019421774 | **0.019100153** | **6.92%** (PLS) |
| MoodTheme56 | 0.016937433 | **0.014728956** | 0.015288421 | **13.04%** (Ridge) |
| Teacher head | Original Bliss Euclidean | Train-standardized Bliss Euclidean | Bliss-only Ridge student Euclidean | Student minus original |
| --- | ---: | ---: | ---: | ---: |
| Genre87 | 0.557959 | 0.482853 | **0.569599** | **+0.011640** |
| MoodTheme56 | 0.442049 | 0.406892 | **0.540662** | **+0.098613** |
