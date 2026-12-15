# Bliss–Essentia association and covariance/CCA study

**2026-12-15 · 65,028 matched tracks · exploratory WP3 research**

This gallery is generated from the two exact operator-approved aggregate JSON reports, not from copied chat illustrations. Original inputs, checksums and producing revisions are in [data/](data/README.md). [Scientific discussion and retrieval protocol](../../docs/bliss-essentia-label-association.md). [Derived numerical summary](figures/summary.json).

## Reproduction

Run from this directory with Node.js 22 or newer (no npm packages or Python environment needed):

```sh
node generate_figures.mjs
node generate_figures.mjs --check
python verify_archive.py  # optional independent verification
````

The generator checks both original SHA-256 hashes and the CCA reference binding, reproduces all SVGs and the derived JSON summary, and checks for exact text drift. It does not open the library, run the analyser or fit a production metric. The source JSON is unchanged. Figure styling and ordering are deterministic; floating-point roundoff across JS engines can affect the last digits of derived calculations. The figures round display values; the original JSON retains full precision. Gray denotes undefined correlation. The SVGs use a white background, explicit axis labels and signed scales; open large matrices at native size for individual labels. The generator is JavaScript rather than the initially proposed Python/Matplotlib to avoid any third-party plotting dependency and allow immediate reproducible rendering from the same implementation.

The dedicated [research archive CI](../../.github/workflows/research-archive.yml) checks exact regeneration, original report byte counts/hashes, all 38 SVG structures and gallery links, plus refusal of tampered source bytes and modified figures on Linux and Windows. No Rust build is necessary for archive-only changes.

## Scope and limits

The full library was explored, not an independent holdout. Both model heads are experimental. Source byte stability and exact-key coverage were reported, but audio identity, catalogue/attempt provenance and artist/album/recording group isolation were not independently verified. No human ground truth or statistical inference. All CCA arms are in-sample; regularized singular values and unpenalized canonical-variate Pearson values are different quantities. Only the exported top eight structure loadings per side for the first five components are available, not complete loading arrays or projection weights. The Tempo histogram is not reconstructible from the quantiles. No private track identifiers or vectors are archived. These figures do not prove improved retrieval or establish a production metric.

## Gallery index

- [Marginal association](#marginal-association)
- [Redundancy and covariance](#redundancy-and-covariance)
- [Variance and tempo](#variance-and-tempo)
- [Canonical correlation](#canonical-correlation)
- [CCA structure loadings](#cca-structure-loadings)

## Marginal association

All marginal results use one matched cohort. Absolute correlations describe association, not learned importance.

### Bliss feature ranking

![Bliss feature ranking](figures/feature-ranking.svg)

[Open full SVG](figures/feature-ranking.svg)

### Association threshold coverage

![Association threshold coverage](figures/label-coverage.svg)

[Open full SVG](figures/label-coverage.svg)

### Complete Bliss × Genre heatmap

![Complete Bliss × Genre heatmap](figures/genre-correlation.svg)

[Open full SVG](figures/genre-correlation.svg)

### Complete Bliss × Moodtheme heatmap

![Complete Bliss × Moodtheme heatmap](figures/moodtheme-correlation.svg)

[Open full SVG](figures/moodtheme-correlation.svg)

### Selected mood correlations

![Selected mood correlations](figures/mood-selected-heatmap.svg)

[Open full SVG](figures/mood-selected-heatmap.svg)

### Strongest association for every genre

![Strongest association for every genre](figures/genre-strongest-label-associations.svg)

[Open full SVG](figures/genre-strongest-label-associations.svg)

### Strongest association for every mood

![Strongest association for every mood](figures/moodtheme-strongest-label-associations.svg)

[Open full SVG](figures/moodtheme-strongest-label-associations.svg)
## Redundancy and covariance

Profile correlations differ from direct feature correlations. Squared singular-value shares are shares of the cross-matrix Frobenius norm. Covariance scales are symmetric and separately labeled for each matrix.

### Correlation of Bliss correlation profiles

![Correlation of Bliss correlation profiles](figures/cross-profile-correlation.svg)

[Open full SVG](figures/cross-profile-correlation.svg)

### SVD of the 23 × 143 cross-correlation matrix

![SVD of the 23 × 143 cross-correlation matrix](figures/cross-svd.svg)

[Open full SVG](figures/cross-svd.svg)

### bliss internal Pearson

![bliss internal Pearson](figures/bliss-internal-correlation.svg)

[Open full SVG](figures/bliss-internal-correlation.svg)

### bliss sample covariance

![bliss sample covariance](figures/bliss-covariance.svg)

[Open full SVG](figures/bliss-covariance.svg)

### genre internal Pearson

![genre internal Pearson](figures/genre-internal-correlation.svg)

[Open full SVG](figures/genre-internal-correlation.svg)

### genre sample covariance

![genre sample covariance](figures/genre-covariance.svg)

[Open full SVG](figures/genre-covariance.svg)

### moodtheme internal Pearson

![moodtheme internal Pearson](figures/moodtheme-internal-correlation.svg)

[Open full SVG](figures/moodtheme-internal-correlation.svg)

### moodtheme sample covariance

![moodtheme sample covariance](figures/moodtheme-covariance.svg)

[Open full SVG](figures/moodtheme-covariance.svg)

### essentia_combined internal Pearson

![essentia_combined internal Pearson](figures/essentia_combined-internal-correlation.svg)

[Open full SVG](figures/essentia_combined-internal-correlation.svg)

### essentia_combined sample covariance

![essentia_combined sample covariance](figures/essentia_combined-covariance.svg)

[Open full SVG](figures/essentia_combined-covariance.svg)
## Variance and tempo

PCA variance is not musical relevance. Expected squared Euclidean contributions are derived from sample variances, not actual configured mixer weights. Tempo values are not interpreted as BPM.

### Standardized cumulative PCA

![Standardized cumulative PCA](figures/pca-cumulative.svg)

[Open full SVG](figures/pca-cumulative.svg)

### Raw versus standardized Bliss PCA

![Raw versus standardized Bliss PCA](figures/bliss-pca.svg)

[Open full SVG](figures/bliss-pca.svg)

### Expected raw Euclidean distance contributions

![Expected raw Euclidean distance contributions](figures/distance-contributions.svg)

[Open full SVG](figures/distance-contributions.svg)

### Stored Tempo quantiles

![Stored Tempo quantiles](figures/tempo-quantiles.svg)

[Open full SVG](figures/tempo-quantiles.svg)
## Canonical correlation

All three fixed ridge arms and all 23 axes; not optimized or independently validated. Unpenalized Pearson values need not decrease monotonically in regularized component order.

### Teacher comparison — singular

![Teacher comparison — singular](figures/cca-head-comparison-singular.svg)

[Open full SVG](figures/cca-head-comparison-singular.svg)

### genre — singular

![genre — singular](figures/cca-genre-singular.svg)

[Open full SVG](figures/cca-genre-singular.svg)

### moodtheme — singular

![moodtheme — singular](figures/cca-moodtheme-singular.svg)

[Open full SVG](figures/cca-moodtheme-singular.svg)

### essentia_combined — singular

![essentia_combined — singular](figures/cca-essentia_combined-singular.svg)

[Open full SVG](figures/cca-essentia_combined-singular.svg)

### Teacher comparison — pearson

![Teacher comparison — pearson](figures/cca-head-comparison-pearson.svg)

[Open full SVG](figures/cca-head-comparison-pearson.svg)

### genre — pearson

![genre — pearson](figures/cca-genre-pearson.svg)

[Open full SVG](figures/cca-genre-pearson.svg)

### moodtheme — pearson

![moodtheme — pearson](figures/cca-moodtheme-pearson.svg)

[Open full SVG](figures/cca-moodtheme-pearson.svg)

### essentia_combined — pearson

![essentia_combined — pearson](figures/cca-essentia_combined-pearson.svg)

[Open full SVG](figures/cca-essentia_combined-pearson.svg)
## CCA structure loadings

The exported strongest signed structure loadings are shown, not model coefficients. Labels of the combined teacher retain the head namespace.

### genre — λ = 0.01

![genre — λ = 0.01](figures/cca-genre-loadings-0p01.svg)

[Open full SVG](figures/cca-genre-loadings-0p01.svg)

### genre — λ = 0.1

![genre — λ = 0.1](figures/cca-genre-loadings-0p1.svg)

[Open full SVG](figures/cca-genre-loadings-0p1.svg)

### genre — λ = 1

![genre — λ = 1](figures/cca-genre-loadings-1.svg)

[Open full SVG](figures/cca-genre-loadings-1.svg)

### moodtheme — λ = 0.01

![moodtheme — λ = 0.01](figures/cca-moodtheme-loadings-0p01.svg)

[Open full SVG](figures/cca-moodtheme-loadings-0p01.svg)

### moodtheme — λ = 0.1

![moodtheme — λ = 0.1](figures/cca-moodtheme-loadings-0p1.svg)

[Open full SVG](figures/cca-moodtheme-loadings-0p1.svg)

### moodtheme — λ = 1

![moodtheme — λ = 1](figures/cca-moodtheme-loadings-1.svg)

[Open full SVG](figures/cca-moodtheme-loadings-1.svg)

### essentia_combined — λ = 0.01

![essentia_combined — λ = 0.01](figures/cca-essentia_combined-loadings-0p01.svg)

[Open full SVG](figures/cca-essentia_combined-loadings-0p01.svg)

### essentia_combined — λ = 0.1

![essentia_combined — λ = 0.1](figures/cca-essentia_combined-loadings-0p1.svg)

[Open full SVG](figures/cca-essentia_combined-loadings-0p1.svg)

### essentia_combined — λ = 1

![essentia_combined — λ = 1](figures/cca-essentia_combined-loadings-1.svg)

[Open full SVG](figures/cca-essentia_combined-loadings-1.svg)
