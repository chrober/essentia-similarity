//! Research-only comparisons of complete multi-label sigmoid profiles.
//! The existing SPI-facing Metric enum and geometry contract are unchanged.
//! Scores here are ranking proxies, NOT calibrated musical similarity or guidance.

use crate::{geometric_similarity, Metric};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ProfileMetric {
    Cosine,
    CenteredCosine,
    Rms,
    WeightedJaccard,
    TopLabel,
    Top6CutoffJaccard,
    Top6RankedJaccard,
    Top12RankedJaccard,
}

impl ProfileMetric {
    pub fn parse(value: &str) -> Result<Self, &'static str> {
        match value {
            "affine_cosine_v1" => Ok(Self::Cosine),
            "affine_centered_cosine_v1" => Ok(Self::CenteredCosine),
            "affine_rms_v1" => Ok(Self::Rms),
            "weighted_jaccard_v1" => Ok(Self::WeightedJaccard),
            "top_label_match_v1" => Ok(Self::TopLabel),
            "top6_cutoff_jaccard_v1" => Ok(Self::Top6CutoffJaccard),
            "top6_ranked_jaccard_v1" => Ok(Self::Top6RankedJaccard),
            "top12_ranked_jaccard_v1" => Ok(Self::Top12RankedJaccard),
            _ => Err("unsupported_versioned_profile_metric"),
        }
    }
}

fn validate_profiles(a: &[f32], b: &[f32]) -> Result<(), &'static str> {
    if a.len() != b.len() || a.is_empty() {
        return Err("dimension_mismatch");
    }
    for vector in [a, b] {
        if !vector
            .iter()
            .all(|x| x.is_finite() && (0.0..=1.0).contains(x))
        {
            return Err("invalid_sigmoid_vector");
        }
        let n = vector.len() as f64;
        let mean = vector.iter().map(|x| f64::from(*x)).sum::<f64>() / n;
        let variance = vector
            .iter()
            .map(|x| (f64::from(*x) - mean).powi(2))
            .sum::<f64>()
            / n;
        if variance <= 1e-10 {
            return Err("degenerate_classification_vector");
        }
    }
    Ok(())
}

fn ranked_indices(vector: &[f32]) -> Vec<usize> {
    let mut indices = (0..vector.len()).collect::<Vec<_>>();
    // Inputs have already passed finite validation. Equal scores use the
    // original label index, including signed zero, as in the Python evaluator.
    indices.sort_by(|&i, &j| {
        vector[j]
            .partial_cmp(&vector[i])
            .expect("validated finite activations")
            .then(i.cmp(&j))
    });
    indices
}

fn top_k(vector: &[f32], k: usize, threshold: f64) -> Vec<f32> {
    let mut selected = vec![0.0; vector.len()];
    for i in ranked_indices(vector).into_iter().take(k) {
        if f64::from(vector[i]) >= threshold {
            selected[i] = vector[i];
        }
    }
    selected
}

fn weighted_jaccard(a: &[f32], b: &[f32], min_denominator: f64) -> Result<f64, &'static str> {
    let (mut numerator, mut denominator) = (0.0, 0.0);
    for (&x, &y) in a.iter().zip(b) {
        numerator += f64::from(x.min(y));
        denominator += f64::from(x.max(y));
    }
    if denominator <= min_denominator {
        return Err("undefined_profile_overlap");
    }
    Ok((numerator / denominator).clamp(0.0, 1.0))
}

/// Compare two profiles of the SAME model and label order. The caller verifies
/// those identities; this function checks dimensions, values and degeneracy.
/// All returned scores are [0,1] and larger means closer under this metric.
/// The affine RMS score is 1-RMS, monotonic in the historical signed 1-2*RMS.
/// Full and sparse Jaccard reproduce the Python evaluator's denominator rules.
/// A cutoff with no active labels abstains instead of inventing a zero score.
pub fn profile_similarity(
    a: &[f32],
    b: &[f32],
    metric: ProfileMetric,
) -> Result<f64, &'static str> {
    match metric {
        ProfileMetric::Cosine => return geometric_similarity(a, b, Metric::Cosine),
        ProfileMetric::CenteredCosine => return geometric_similarity(a, b, Metric::CenteredCosine),
        _ => {}
    }
    validate_profiles(a, b)?;
    match metric {
        ProfileMetric::Rms => {
            let mean_squared = a
                .iter()
                .zip(b)
                .map(|(&x, &y)| (f64::from(x) - f64::from(y)).powi(2))
                .sum::<f64>()
                / a.len() as f64;
            Ok((1.0 - mean_squared.sqrt()).clamp(0.0, 1.0))
        }
        ProfileMetric::WeightedJaccard => weighted_jaccard(a, b, 1e-12),
        ProfileMetric::TopLabel => Ok(if ranked_indices(a)[0] == ranked_indices(b)[0] {
            1.0
        } else {
            0.0
        }),
        ProfileMetric::Top6CutoffJaccard => {
            weighted_jaccard(&top_k(a, 6, 0.10), &top_k(b, 6, 0.10), 0.0)
        }
        ProfileMetric::Top6RankedJaccard => {
            weighted_jaccard(&top_k(a, 6, 0.0), &top_k(b, 6, 0.0), 0.0)
        }
        ProfileMetric::Top12RankedJaccard => {
            weighted_jaccard(&top_k(a, 12, 0.0), &top_k(b, 12, 0.0), 0.0)
        }
        ProfileMetric::Cosine | ProfileMetric::CenteredCosine => unreachable!(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const METRICS: [ProfileMetric; 8] = [
        ProfileMetric::Cosine,
        ProfileMetric::CenteredCosine,
        ProfileMetric::Rms,
        ProfileMetric::WeightedJaccard,
        ProfileMetric::TopLabel,
        ProfileMetric::Top6CutoffJaccard,
        ProfileMetric::Top6RankedJaccard,
        ProfileMetric::Top12RankedJaccard,
    ];

    fn close(actual: f64, expected: f64) {
        assert!((actual - expected).abs() < 1e-12, "{actual} != {expected}");
    }

    #[test]
    fn exact_binary_fraction_reference_and_label_disagreement() {
        let a = [0.75, 0.5, 0.25, 0.0];
        let b = [0.5, 0.75, 0.0, 0.25];
        let expected = [13.0 / 14.0, 0.8, 0.75, 0.5, 0.0, 0.5, 0.5, 0.5];
        for (metric, expected) in METRICS.into_iter().zip(expected) {
            close(profile_similarity(&a, &b, metric).unwrap(), expected);
            close(profile_similarity(&b, &a, metric).unwrap(), expected);
            close(profile_similarity(&a, &a, metric).unwrap(), 1.0);
        }
    }

    #[test]
    fn shared_baseline_guard_and_cutoff_abstention() {
        let a = [0.01, 0.03, 0.04, 0.02];
        let b = [0.02, 0.01, 0.03, 0.04];
        assert_eq!(
            profile_similarity(&a, &b, ProfileMetric::Top6CutoffJaccard),
            Err("undefined_profile_overlap")
        );
        assert!(profile_similarity(&a, &b, ProfileMetric::Top6RankedJaccard).is_ok());
        for metric in METRICS {
            for invalid in [
                vec![],
                vec![0.5; 4],
                vec![0.0; 4],
                vec![0.1, f32::NAN, 0.2, 0.3],
                vec![0.1, f32::INFINITY, 0.2, 0.3],
                vec![0.1, -0.2, 0.2, 0.3],
                vec![0.1, 1.2, 0.2, 0.3],
                vec![0.1, 0.2],
            ] {
                assert!(profile_similarity(&a, &invalid, metric).is_err());
            }
        }
    }

    #[test]
    fn top_k_boundary_ties_use_original_class_index() {
        let a = [0.75, 0.75, 0.75, 0.75, 0.75, 0.5, 0.5, 0.0];
        let b = [0.75, 0.75, 0.75, 0.75, 0.75, 0.0, 0.5, 0.5];
        close(
            profile_similarity(&a, &b, ProfileMetric::Top6RankedJaccard).unwrap(),
            3.75 / 4.75,
        );
        close(
            profile_similarity(&a, &b, ProfileMetric::Top12RankedJaccard).unwrap(),
            4.25 / 5.25,
        );
        close(
            profile_similarity(&a, &b, ProfileMetric::TopLabel).unwrap(),
            1.0,
        );
    }

    #[test]
    fn research_extensions_do_not_expand_the_existing_spi_metric_parser() {
        assert!(ProfileMetric::parse("weighted_jaccard_v1").is_ok());
        assert!(ProfileMetric::parse("weighted_jaccard").is_err());
        assert!(Metric::parse("weighted_jaccard_v1").is_err());
    }
}
