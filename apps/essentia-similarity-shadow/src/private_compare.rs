//! Explicit local-only paired comparison; never used by the native SPI.
use crate::Candidate;
use essentia_feature_store::{inspect, ModelLookup};
use essentia_similarity_core::research::{profile_similarity, ProfileMetric};
use serde::{Deserialize, Serialize};
use std::collections::HashSet;
use std::fs::{File, OpenOptions};
use std::io::{Read, Write};
use std::path::Path;

const REQUEST: &str = "essentia-private-profile-comparison-v1";
const METRICS: [&str; 8] = [
    "affine_cosine_v1",
    "affine_centered_cosine_v1",
    "affine_rms_v1",
    "weighted_jaccard_v1",
    "top_label_match_v1",
    "top6_cutoff_jaccard_v1",
    "top6_ranked_jaccard_v1",
    "top12_ranked_jaccard_v1",
];

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    schema: String,
    mode: String,
    private_scores_opt_in: bool,
    experimental_preview_opt_in: bool,
    feature_database: String,
    anchor_track_file: String,
    genre_model_key: String,
    moodtheme_model_key: String,
    candidates: Vec<Candidate>,
}

#[derive(Serialize)]
struct CandidateScore {
    baseline_rank: usize,
    score: Option<f64>,
    shadow_rank: Option<usize>,
    unavailable_reason: Option<&'static str>,
}

#[derive(Serialize)]
struct MetricComparison {
    metric: &'static str,
    scored_count: usize,
    complete_pool: bool,
    candidates: Vec<CandidateScore>,
}

#[derive(Serialize)]
struct HeadComparison {
    model_id: &'static str,
    expected_model_key: String,
    anchor_status: &'static str,
    metrics: Vec<MetricComparison>,
}

#[derive(Serialize)]
struct Report {
    schema: &'static str,
    candidate_count: usize,
    experimental_preview_opt_in: bool,
    heads: Vec<HeadComparison>,
    production_metric_selected: bool,
    playlist_or_queue_mutated: bool,
}

fn validate(req: &Request) -> Result<(), &'static str> {
    if req.schema != REQUEST || req.mode != "shadow_only" || !req.private_scores_opt_in {
        return Err("explicit_private_research_opt_in_required");
    }
    let valid_key = |s: &str| !s.is_empty() && s.len() <= 4096 && !s.contains('\0');
    if !Path::new(&req.feature_database).is_absolute()
        || !valid_key(&req.feature_database)
        || !valid_key(&req.anchor_track_file)
        || !valid_key(&req.genre_model_key)
        || !valid_key(&req.moodtheme_model_key)
        || !(2..=50).contains(&req.candidates.len())
    {
        return Err("invalid_bounded_comparison_request");
    }
    let mut ids = HashSet::new();
    let mut keys = HashSet::from([req.anchor_track_file.as_str()]);
    let mut ranks = HashSet::new();
    for c in &req.candidates {
        if !valid_key(&c.candidate_id)
            || !valid_key(&c.track_file)
            || !c.admitted_by_host
            || c.baseline_rank >= req.candidates.len()
            || !ids.insert(c.candidate_id.as_str())
            || !keys.insert(c.track_file.as_str())
            || !ranks.insert(c.baseline_rank)
        {
            return Err("untrusted_or_duplicate_candidate_pool");
        }
    }
    Ok(())
}

fn checked_head<'a>(
    head: Option<&'a ModelLookup>,
    expected_key: &str,
    experimental: bool,
) -> Result<&'a ModelLookup, &'static str> {
    let head = head.ok_or("requested_head_missing")?;
    match head.status {
        "validated" => {}
        "experimental" if experimental => {}
        "missing" => return Err("feature_row_missing"),
        "invalid" => return Err("invalid_feature_row"),
        "unvalidated" | "experimental" => return Err("reference_validation_missing"),
        _ => return Err("unexpected_feature_status"),
    }
    if head.model_key.as_deref() != Some(expected_key) {
        return Err("feature_model_fingerprint_mismatch");
    }
    if head.labels.is_none() || head.scores_f32.is_none() {
        return Err("feature_vector_not_available");
    }
    Ok(head)
}

fn compare(req: &Request) -> Result<Report, &'static str> {
    validate(req)?;
    let mut candidates = req.candidates.iter().collect::<Vec<_>>();
    candidates.sort_by_key(|c| c.baseline_rank);
    let keys = std::iter::once(req.anchor_track_file.clone())
        .chain(candidates.iter().map(|c| c.track_file.clone()))
        .collect::<Vec<_>>();
    // One read-only transaction for both heads, not one DB read per metric.
    let rows = inspect(
        Path::new(&req.feature_database),
        &keys,
        "genre,moodtheme",
        req.experimental_preview_opt_in,
    )
    .map_err(|_| "read_only_sidecar_unavailable_or_schema_mismatch")?;
    if rows.len() != keys.len() || rows.iter().zip(&keys).any(|(r, k)| r.track_file != *k) {
        return Err("incomplete_or_misaligned_feature_lookup");
    }

    let mut heads = Vec::new();
    for (model_id, model_key) in [
        ("genre", &req.genre_model_key),
        ("moodtheme", &req.moodtheme_model_key),
    ] {
        let anchor = checked_head(
            rows[0].models.get(model_id),
            model_key,
            req.experimental_preview_opt_in,
        );
        let mut metrics = Vec::new();
        for name in METRICS {
            let metric = ProfileMetric::parse(name)?;
            let mut scored = Vec::new();
            for (candidate, row) in candidates.iter().zip(&rows[1..]) {
                let score = anchor.and_then(|a| {
                    let b = checked_head(
                        row.models.get(model_id),
                        model_key,
                        req.experimental_preview_opt_in,
                    )?;
                    if a.labels != b.labels {
                        return Err("class_label_order_mismatch");
                    }
                    profile_similarity(
                        a.scores_f32
                            .as_deref()
                            .ok_or("feature_vector_not_available")?,
                        b.scores_f32
                            .as_deref()
                            .ok_or("feature_vector_not_available")?,
                        metric,
                    )
                });
                scored.push(CandidateScore {
                    baseline_rank: candidate.baseline_rank,
                    score: score.ok(),
                    shadow_rank: None,
                    unavailable_reason: score.err(),
                });
            }
            let scored_count = scored.iter().filter(|c| c.score.is_some()).count();
            let complete_pool = scored_count == scored.len();
            // Partial observations stay visible, but never claim a ranking
            // against an incomplete cohort. Equal scores retain Bliss order.
            if complete_pool {
                let mut order = (0..scored.len()).collect::<Vec<_>>();
                order.sort_by(|&a, &b| {
                    scored[b]
                        .score
                        .unwrap()
                        .total_cmp(&scored[a].score.unwrap())
                        .then(a.cmp(&b))
                });
                for (rank, index) in order.into_iter().enumerate() {
                    scored[index].shadow_rank = Some(rank);
                }
            }
            metrics.push(MetricComparison {
                metric: name,
                scored_count,
                complete_pool,
                candidates: scored,
            });
        }
        heads.push(HeadComparison {
            model_id,
            expected_model_key: model_key.clone(),
            anchor_status: match anchor {
                Ok(a) => a.status,
                Err(reason) => reason,
            },
            metrics,
        });
    }
    Ok(Report {
        schema: "essentia-private-profile-comparison-result-v1",
        candidate_count: candidates.len(),
        experimental_preview_opt_in: req.experimental_preview_opt_in,
        heads,
        production_metric_selected: false,
        playlist_or_queue_mutated: false,
    })
}

pub(crate) fn run_file(input: &Path, output: &Path) -> Result<usize, &'static str> {
    // Limit the actual read, including for oversized or special files.
    let file = File::open(input).map_err(|_| "comparison_request_unreadable")?;
    let mut bytes = Vec::new();
    file.take(100_001)
        .read_to_end(&mut bytes)
        .map_err(|_| "comparison_request_unreadable")?;
    if bytes.len() > 100_000 {
        return Err("comparison_request_exceeds_bound");
    }
    let req: Request = serde_json::from_slice(&bytes).map_err(|_| "invalid_comparison_request")?;
    let report = compare(&req)?;
    let encoded = serde_json::to_vec_pretty(&report).map_err(|_| "report_serialization_failed")?;
    if encoded.len() > 256 * 1024 {
        return Err("private_report_exceeds_bound");
    }
    if !output.is_absolute() {
        return Err("absolute_private_report_path_required");
    }
    // Caller must supply a trusted, access-controlled local directory.
    // create_new refuses existing files, including source DB and symlinks.
    let mut options = OpenOptions::new();
    options.write(true).create_new(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        options.mode(0o600);
    }
    let mut file = options
        .open(output)
        .map_err(|_| "private_report_create_failed")?;
    if file.write_all(&encoded).is_err() || file.sync_all().is_err() {
        drop(file);
        let _ = std::fs::remove_file(output);
        return Err("private_report_write_failed");
    }
    Ok(report.candidate_count)
}
