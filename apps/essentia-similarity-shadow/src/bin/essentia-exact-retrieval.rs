//! Offline exact nearest-neighbor experiment over caller-owned eligibility.
//! No Bliss database, host API, active guidance or live player dependencies.
use essentia_feature_store::{visit_exact_features, ModelLookup};
use essentia_similarity_core::research::{profile_similarity, ProfileMetric};
use essentia_similarity_core::retrieval::ExactTopK;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashSet};
use std::fs::{File, OpenOptions};
use std::io::{Read, Write};
use std::path::Path;
use std::process::ExitCode;
use std::time::Instant;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    schema: String,
    mode: String,
    private_retrieval_opt_in: bool,
    experimental_preview_opt_in: bool,
    feature_database: String,
    anchor_track_file: String,
    model_id: String,
    expected_model_key: String,
    metric: String,
    top_k: usize,
    eligible_track_files: Vec<String>,
}

#[derive(Serialize)]
struct NeighborResult {
    eligible_ordinal: usize,
    score: f64,
}

#[derive(Serialize)]
struct Report {
    schema: &'static str,
    model_id: String,
    expected_model_key: String,
    metric: String,
    anchor_status: &'static str,
    eligible_count: usize,
    scored_count: usize,
    unavailable_counts: BTreeMap<&'static str, usize>,
    requested_top_k: usize,
    results: Vec<NeighborResult>,
    elapsed_millis: u128,
    production_metric_selected: bool,
    playlist_or_queue_mutated: bool,
}

fn head<'a>(h: Option<&'a ModelLookup>, req: &Request) -> Result<&'a ModelLookup, &'static str> {
    let h = h.ok_or("requested_head_missing")?;
    match h.status {
        "validated" => {}
        "experimental" if req.experimental_preview_opt_in => {}
        "missing" => return Err("feature_row_missing"),
        "invalid" => return Err("invalid_feature_row"),
        "unvalidated" | "experimental" => return Err("reference_validation_missing"),
        _ => return Err("unexpected_feature_status"),
    }
    if h.model_key.as_deref() != Some(req.expected_model_key.as_str()) {
        return Err("feature_model_fingerprint_mismatch");
    }
    if h.labels.is_none() || h.scores_f32.is_none() {
        return Err("feature_vector_not_available");
    }
    Ok(h)
}

fn retrieve(req: &Request) -> Result<Report, &'static str> {
    let start = Instant::now();
    if req.schema != "essentia-exact-eligible-retrieval-v1"
        || req.mode != "offline_research"
        || !req.private_retrieval_opt_in
        || !matches!(req.model_id.as_str(), "genre" | "moodtheme")
        || !matches!(
            req.metric.as_str(),
            "affine_cosine_v1" | "affine_centered_cosine_v1" | "weighted_jaccard_v1"
        )
        || !Path::new(&req.feature_database).is_absolute()
        || !(1..=250_000).contains(&req.eligible_track_files.len())
    {
        return Err("unsupported_retrieval_request");
    }
    let valid_key = |s: &str| !s.is_empty() && s.len() <= 4096 && !s.contains('\0');
    if !valid_key(&req.feature_database)
        || !valid_key(&req.anchor_track_file)
        || !valid_key(&req.expected_model_key)
    {
        return Err("invalid_retrieval_identity");
    }
    let mut keys = HashSet::from([req.anchor_track_file.as_str()]);
    for key in &req.eligible_track_files {
        if !valid_key(key) || !keys.insert(key.as_str()) {
            return Err("duplicate_or_invalid_eligible_key");
        }
    }
    drop(keys);
    let metric = ProfileMetric::parse(&req.metric)?;
    let mut best = ExactTopK::new(req.top_k)?;
    let ordered = std::iter::once(req.anchor_track_file.clone())
        .chain(req.eligible_track_files.iter().cloned())
        .collect::<Vec<_>>();
    let mut seen = 0;
    let mut anchor: Option<ModelLookup> = None;
    let mut anchor_status = "anchor_not_read";
    let mut scored = 0;
    let mut unavailable = BTreeMap::new();
    let mut invalid_alignment = false;
    visit_exact_features(
        Path::new(&req.feature_database),
        &ordered,
        &req.model_id,
        req.experimental_preview_opt_in,
        |mut row| {
            let index = seen;
            seen += 1;
            if ordered.get(index) != Some(&row.track_file) {
                invalid_alignment = true;
                return;
            }
            if index == 0 {
                let found = row.models.remove(&req.model_id);
                match head(found.as_ref(), req).and_then(|h| {
                    let v = h
                        .scores_f32
                        .as_deref()
                        .ok_or("feature_vector_not_available")?;
                    profile_similarity(v, v, metric)?;
                    Ok(h.status)
                }) {
                    Ok(status) => {
                        anchor_status = status;
                        anchor = found;
                    }
                    Err(reason) => anchor_status = reason,
                }
                return;
            }
            let score = match anchor.as_ref() {
                None => Err("anchor_unavailable"),
                Some(a) => head(row.models.get(&req.model_id), req).and_then(|b| {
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
                }),
            };
            match score.and_then(|s| best.offer(index - 1, s)) {
                Ok(()) => scored += 1,
                Err(reason) => *unavailable.entry(reason).or_insert(0) += 1,
            }
        },
    )
    .map_err(|_| "read_only_retrieval_snapshot_failed")?;
    if invalid_alignment || seen != ordered.len() {
        return Err("incomplete_or_misaligned_retrieval_snapshot");
    }
    Ok(Report {
        schema: "essentia-exact-eligible-retrieval-result-v1",
        model_id: req.model_id.clone(),
        expected_model_key: req.expected_model_key.clone(),
        metric: req.metric.clone(),
        anchor_status,
        eligible_count: req.eligible_track_files.len(),
        scored_count: scored,
        unavailable_counts: unavailable,
        requested_top_k: req.top_k,
        results: best
            .finish()
            .into_iter()
            .map(|n| NeighborResult {
                eligible_ordinal: n.ordinal,
                score: n.score,
            })
            .collect(),
        elapsed_millis: start.elapsed().as_millis(),
        production_metric_selected: false,
        playlist_or_queue_mutated: false,
    })
}

fn run(input: &Path, output: &Path) -> Result<usize, &'static str> {
    const LIMIT: u64 = 64 * 1024 * 1024;
    let mut bytes = Vec::new();
    File::open(input)
        .map_err(|_| "retrieval_request_unreadable")?
        .take(LIMIT + 1)
        .read_to_end(&mut bytes)
        .map_err(|_| "retrieval_request_unreadable")?;
    if bytes.len() as u64 > LIMIT || !output.is_absolute() {
        return Err("invalid_bounded_local_paths");
    }
    let req: Request = serde_json::from_slice(&bytes).map_err(|_| "invalid_retrieval_request")?;
    let report = retrieve(&req)?;
    let encoded = serde_json::to_vec_pretty(&report).map_err(|_| "report_serialization_failed")?;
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
    Ok(report.eligible_count)
}

fn main() -> ExitCode {
    let args = std::env::args_os().collect::<Vec<_>>();
    if args.len() != 5 || args[1] != "--request" || args[3] != "--private-report" {
        eprintln!("Expected --request <local-file> --private-report <new-file>");
        return ExitCode::from(2);
    }
    match run(Path::new(&args[2]), Path::new(&args[4])) {
        Ok(count) => {
            println!("Private retrieval report created for {count} eligible keys");
            ExitCode::SUCCESS
        }
        Err(reason) => {
            eprintln!("Offline retrieval refused: {reason}");
            ExitCode::from(2)
        }
    }
}
