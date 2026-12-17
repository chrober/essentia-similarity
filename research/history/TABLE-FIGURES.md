# Earlier documented-table figures

These 11 SVGs are newly generated from exact preserved October Markdown tables (and a verbatim 100-song table excerpt). They are **not reconstructed original JSON reports**, not new benchmark executions and not independent confirmation. MTT correct percentages are computed from the original integer counts / 293; all other plotted values are the reported table values, including their original precision. The CCMSim charts are only the published subsets preserved in the original document; the remaining rows are unavailable. Synthetic WP2 results are isolated from real studies. The figure manifests bind exact Git blob identities of their input documents.

Reproduce with Node.js 22: `node research/history/generate_table_figures.mjs`, followed by `node research/history/generate_table_figures.mjs --check`.

## External real benchmarks

### MTT — majority agreement and coverage

![MTT — majority agreement and coverage](table-figures/mtt-majority.svg)

[Open SVG](table-figures/mtt-majority.svg) · [Documented source](originals/bliss-mood-poc/docs/wp1-e1-verified-public-benchmark-evidence-20261030.md)

### FMA — screened genre retrieval

![FMA — screened genre retrieval](table-figures/fma-validation.svg)

[Open SVG](table-figures/fma-validation.svg) · [Documented source](originals/bliss-mood-poc/docs/wp1-e1-verified-public-benchmark-evidence-20261030.md)

### DEAM — mood and valence/arousal agreement

![DEAM — mood and valence/arousal agreement](table-figures/deam-va.svg)

[Open SVG](table-figures/deam-va.svg) · [Documented source](originals/bliss-mood-poc/docs/wp1-e1-verified-public-benchmark-evidence-20261030.md)

### CCMSim — third-party published model excerpt

![CCMSim — third-party published model excerpt](table-figures/ccmsim-published-models.svg)

[Open SVG](table-figures/ccmsim-published-models.svg) · [Documented source](originals/bliss-mood-poc/docs/wp1-e7-ccmsim-published-baselines-20261030.md)

### CCMSim — published within/cross-source excerpt

![CCMSim — published within/cross-source excerpt](table-figures/ccmsim-strata.svg)

[Open SVG](table-figures/ccmsim-strata.svg) · [Documented source](originals/bliss-mood-poc/docs/wp1-e7-ccmsim-published-baselines-20261030.md)

## 100-song exploratory teacher study

### WP3 — selected training associations and holdout

![WP3 — selected training associations and holdout](table-figures/wp3-100-associations.svg)

[Open SVG](table-figures/wp3-100-associations.svg) · [Documented source](wp3-100-table-excerpt.md)

### WP3 — held-out teacher output prediction

![WP3 — held-out teacher output prediction](table-figures/wp3-100-mae.svg)

[Open SVG](table-figures/wp3-100-mae.svg) · [Documented source](wp3-100-table-excerpt.md)

### WP3 — held-out teacher distance agreement

![WP3 — held-out teacher distance agreement](table-figures/wp3-100-geometry.svg)

[Open SVG](table-figures/wp3-100-geometry.svg) · [Documented source](wp3-100-table-excerpt.md)

## Fictional personal-learning studies

### WP2-P3 — fictional learning curves

![WP2-P3 — fictional learning curves](table-figures/wp2-p3-learning.svg)

[Open SVG](table-figures/wp2-p3-learning.svg) · [Documented source](originals/bliss-mood-poc/docs/wp2-p3-fictional-grouped-metric-learning-20261030.md)

### WP2-P4 — fictional calibrated blend

![WP2-P4 — fictional calibrated blend](table-figures/wp2-p4-blend.svg)

[Open SVG](table-figures/wp2-p4-blend.svg) · [Documented source](originals/bliss-mood-poc/docs/wp2-p4-fictional-calibration-validation-20261030.md)

### WP2-P4 — fictional sealed-test Brier scores

![WP2-P4 — fictional sealed-test Brier scores](table-figures/wp2-p4-brier.svg)

[Open SVG](table-figures/wp2-p4-brier.svg) · [Documented source](originals/bliss-mood-poc/docs/wp2-p4-fictional-calibration-validation-20261030.md)
