//! Explicit, experimental composition of existing profile geometries.
//! No player, storage, transport, training or production calibration contract.
use crate::research::{profile_similarity, ProfileMetric};
use std::collections::BTreeSet;

pub const COMPOSITE_VERSION: &str = "fixed_weight_profile_cost_v1";
pub const CONTEXT_VERSION: &str = "mean_pair_cost_v1";

/// Model and label order are fixed for the entire metric experiment.
#[derive(Clone, Debug)]
pub struct HeadMetric {
    pub model_key: String,
    pub labels: Vec<String>,
    pub metric: ProfileMetric,
    pub weight: f64,
}

#[derive(Clone, Copy, Debug)]
pub struct ProfileRef<'a> {
    pub model_key: &'a str,
    pub labels: &'a [String],
    pub values: &'a [f32],
}

/// Only admitted, current, compatible sigmoid heads belong here.
/// The caller verifies source provenance and reference-validation opt-in.
#[derive(Clone, Copy, Debug, Default)]
pub struct TrackProfiles<'a> {
    pub genre: Option<ProfileRef<'a>>,
    pub moodtheme: Option<ProfileRef<'a>>,
}

/// Fixed weights across all comparisons; no candidate-dependent reweighting.
/// Research score in [0,1], lower is closer, NOT a calibrated route cost.
#[derive(Clone, Debug)]
pub struct MetricPlan {
    genre: Option<HeadMetric>,
    moodtheme: Option<HeadMetric>,
    total: f64,
}

fn validate_head(head: &HeadMetric, dimensions: usize) -> Result<(), &'static str> {
    if head.model_key.is_empty()
        || head.model_key.contains('\0')
        || head.labels.len() != dimensions
        || head.labels.iter().any(|label| label.is_empty())
        || head.labels.iter().collect::<BTreeSet<_>>().len() != dimensions
        || !head.weight.is_finite()
        || !(0.0..=1.0).contains(&head.weight)
        || head.weight == 0.0
    {
        return Err("invalid_head_metric");
    }
    Ok(())
}

fn component_cost(
    spec: &HeadMetric,
    left: Option<ProfileRef<'_>>,
    right: Option<ProfileRef<'_>>,
) -> Result<f64, &'static str> {
    let a = left.ok_or("required_head_missing")?;
    let b = right.ok_or("required_head_missing")?;
    for p in [a, b] {
        if p.model_key != spec.model_key {
            return Err("model_fingerprint_mismatch");
        }
        if p.labels != spec.labels.as_slice() {
            return Err("label_order_mismatch");
        }
        if p.values.len() != spec.labels.len() {
            return Err("dimension_mismatch");
        }
    }
    Ok(1.0 - profile_similarity(a.values, b.values, spec.metric)?)
}

impl MetricPlan {
    pub fn new(
        genre: Option<HeadMetric>,
        moodtheme: Option<HeadMetric>,
    ) -> Result<Self, &'static str> {
        let mut total = 0.0;
        for (head, dim) in [(&genre, 87), (&moodtheme, 56)] {
            if let Some(head) = head {
                validate_head(head, dim)?;
                total += head.weight;
            }
        }
        if total == 0.0 {
            return Err("no_active_head");
        }
        Ok(Self {
            genre,
            moodtheme,
            total,
        })
    }

    pub fn pair_cost(
        &self,
        left: TrackProfiles<'_>,
        right: TrackProfiles<'_>,
    ) -> Result<f64, &'static str> {
        let mut sum = 0.0;
        for (spec, a, b) in [
            (&self.genre, left.genre, right.genre),
            (&self.moodtheme, left.moodtheme, right.moodtheme),
        ] {
            if let Some(spec) = spec {
                sum += (spec.weight / self.total) * component_cost(spec, a, b)?;
            }
        }
        Ok(sum.clamp(0.0, 1.0))
    }

    /// Explicit equal-anchor mean, not an Adaptive or directional transition
    /// model. The caller selects the context window. Repeated occurrences are
    /// retained; ordering does not intentionally affect this baseline.
    pub fn mean_context_cost(
        &self,
        anchors: &[TrackProfiles<'_>],
        candidate: TrackProfiles<'_>,
    ) -> Result<f64, &'static str> {
        if !(1..=32).contains(&anchors.len()) {
            return Err("invalid_context_size");
        }
        let mut sum = 0.0;
        for anchor in anchors {
            sum += self.pair_cost(*anchor, candidate)?;
        }
        Ok((sum / anchors.len() as f64).clamp(0.0, 1.0))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn spec(dim: usize, key: &str, weight: f64, metric: ProfileMetric) -> HeadMetric {
        HeadMetric {
            model_key: key.to_owned(),
            labels: (0..dim).map(|i| format!("label{i}")).collect(),
            metric,
            weight,
        }
    }

    fn view<'a>(head: &'a HeadMetric, values: &'a [f32]) -> ProfileRef<'a> {
        ProfileRef {
            model_key: &head.model_key,
            labels: &head.labels,
            values,
        }
    }

    fn close(a: f64, b: f64) {
        assert!((a - b).abs() <= 1e-12, "{a} != {b}");
    }

    #[test]
    fn composition_and_context_match_independent_components() {
        let g = spec(87, "genre-pin", 0.75, ProfileMetric::CenteredCosine);
        let m = spec(56, "mood-pin", 0.25, ProfileMetric::WeightedJaccard);
        let gv: Vec<_> = (0..87).map(|i| i as f32 / 100.0).collect();
        let mv: Vec<_> = (0..56).map(|i| i as f32 / 100.0).collect();
        let reversed: Vec<_> = gv.iter().rev().copied().collect();
        let a = TrackProfiles {
            genre: Some(view(&g, &gv)),
            moodtheme: Some(view(&m, &mv)),
        };
        let b = TrackProfiles {
            genre: Some(view(&g, &reversed)),
            moodtheme: Some(view(&m, &mv)),
        };
        let plan = MetricPlan::new(Some(g.clone()), Some(m.clone())).unwrap();
        let expected = 0.75 * (1.0 - profile_similarity(&gv, &reversed, g.metric).unwrap());
        close(plan.pair_cost(a, b).unwrap(), expected);
        close(plan.pair_cost(b, a).unwrap(), expected);
        close(plan.pair_cost(a, a).unwrap(), 0.0);
        close(plan.mean_context_cost(&[a], b).unwrap(), expected);
        close(
            plan.mean_context_cost(&[a, b, a], b).unwrap(),
            expected * 2.0 / 3.0,
        );
        close(
            plan.mean_context_cost(&[a, b], b).unwrap(),
            plan.mean_context_cost(&[b, a], b).unwrap(),
        );
        assert!(plan.mean_context_cost(&[], b).is_err());
        assert!(plan.mean_context_cost(&[a; 33], b).is_err());
    }

    #[test]
    fn incompatible_or_missing_heads_do_not_change_weights() {
        let g = spec(87, "genre-pin", 0.5, ProfileMetric::CenteredCosine);
        let m = spec(56, "mood-pin", 0.5, ProfileMetric::Cosine);
        let gv: Vec<_> = (0..87).map(|i| i as f32 / 100.0).collect();
        let mv: Vec<_> = (0..56).map(|i| i as f32 / 100.0).collect();
        let complete = TrackProfiles {
            genre: Some(view(&g, &gv)),
            moodtheme: Some(view(&m, &mv)),
        };
        let partial = TrackProfiles {
            moodtheme: None,
            ..complete
        };
        let plan = MetricPlan::new(Some(g.clone()), Some(m.clone())).unwrap();
        assert_eq!(
            plan.pair_cost(complete, partial),
            Err("required_head_missing")
        );
        assert!(plan
            .mean_context_cost(&[complete, partial], complete)
            .is_err());
        let mut wrong = view(&g, &gv);
        wrong.model_key = "same-family-other-pin";
        let invalid = TrackProfiles {
            genre: Some(wrong),
            ..complete
        };
        assert_eq!(
            plan.pair_cost(complete, invalid),
            Err("model_fingerprint_mismatch")
        );
        let mut labels = g.labels.clone();
        labels.swap(0, 1);
        wrong = view(&g, &gv);
        wrong.labels = &labels;
        let invalid = TrackProfiles {
            genre: Some(wrong),
            ..complete
        };
        assert_eq!(
            plan.pair_cost(complete, invalid),
            Err("label_order_mismatch")
        );
        let flat = [0.5; 87];
        let invalid = TrackProfiles {
            genre: Some(view(&g, &flat)),
            ..complete
        };
        assert!(plan.pair_cost(complete, invalid).is_err());
        let genre_only = MetricPlan::new(Some(g.clone()), None).unwrap();
        close(genre_only.pair_cost(complete, partial).unwrap(), 0.0);
    }

    #[test]
    fn invalid_configuration_is_rejected() {
        assert!(MetricPlan::new(None, None).is_err());
        for weight in [0.0, -0.5, 1.1, f64::NAN, f64::INFINITY] {
            assert!(
                MetricPlan::new(Some(spec(87, "pin", weight, ProfileMetric::Rms)), None).is_err()
            );
        }
        assert!(MetricPlan::new(Some(spec(56, "pin", 1.0, ProfileMetric::Rms)), None).is_err());
        let mut duplicate = spec(87, "pin", 1.0, ProfileMetric::Rms);
        duplicate.labels[1] = duplicate.labels[0].clone();
        assert!(MetricPlan::new(Some(duplicate), None).is_err());
    }
}
