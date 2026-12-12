//! Offline composite/context retrieval; not an external engine interface.
use essentia_feature_store::{PinnedFeatureReader, TrackFeatureLookup};
use essentia_similarity_core::composite::{
    HeadMetric, MetricPlan, ProfileRef, TrackProfiles, COMPOSITE_VERSION, CONTEXT_VERSION,
};
use essentia_similarity_core::research::ProfileMetric;
use essentia_similarity_core::retrieval::ExactTopK;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashSet};
use std::fs::{File, OpenOptions};
use std::io::{Read, Write};
use std::path::Path;
use std::process::ExitCode;
use std::time::Instant;

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct HeadConfig {
    expected_model_key: String,
    metric: String,
    weight: f64,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    schema: String,
    mode: String,
    private_retrieval_opt_in: bool,
    closed_snapshot_opt_in: bool,
    experimental_preview_opt_in: bool,
    feature_database: String,
    anchor_track_files: Vec<String>,
    heads: BTreeMap<String, HeadConfig>,
    top_k: usize,
    eligible_track_files: Vec<String>,
}

#[derive(Serialize)]
struct NeighborResult {
    eligible_ordinal: usize,
    cost: f64,
}

#[derive(Serialize)]
struct Report<'a> {
    schema: &'static str,
    composite: &'static str,
    context: &'static str,
    heads: &'a BTreeMap<String, HeadConfig>,
    anchor_occurrences: usize,
    distinct_anchors: usize,
    eligible_count: usize,
    scored_count: usize,
    unavailable_counts: BTreeMap<&'static str, usize>,
    requested_top_k: usize,
    results: Vec<NeighborResult>,
    elapsed_millis: u128,
    production_metric_selected: bool,
    source_bytes_verified: bool,
    source_provenance_verified: bool,
    playlist_or_queue_mutated: bool,
}

fn valid_key(s: &str) -> bool {
    !s.is_empty() && s.len() <= 4096 && !s.contains('\0')
}

fn closed_file(path: &Path) -> Result<(), &'static str> {
    if !path.is_absolute() || !path.is_file() {
        return Err("closed_snapshot_required");
    }
    for suffix in ["-wal", "-shm", "-journal"] {
        let mut name = path.as_os_str().to_os_string();
        name.push(suffix);
        match std::fs::symlink_metadata(name) {
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => {}
            _ => return Err("closed_snapshot_required"),
        }
    }
    Ok(())
}

fn profile<'a>(
    row: &'a TrackFeatureLookup,
    model: &str,
    config: &HeadConfig,
    preview: bool,
) -> Result<ProfileRef<'a>, &'static str> {
    let h = row.models.get(model).ok_or("required_head_missing")?;
    match h.status {
        "validated" => {}
        "experimental" if preview => {}
        "missing" => return Err("feature_row_missing"),
        "invalid" => return Err("invalid_feature_row"),
        "unvalidated" | "experimental" => return Err("reference_validation_missing"),
        _ => return Err("unexpected_feature_status"),
    }
    if h.model_key.as_deref() != Some(config.expected_model_key.as_str()) {
        return Err("feature_model_fingerprint_mismatch");
    }
    Ok(ProfileRef {
        model_key: h.model_key.as_deref().ok_or("required_head_missing")?,
        labels: h.labels.as_deref().ok_or("required_head_missing")?,
        values: h.scores_f32.as_deref().ok_or("required_head_missing")?,
    })
}

fn profiles<'a>(
    row: &'a TrackFeatureLookup,
    req: &Request,
) -> Result<TrackProfiles<'a>, &'static str> {
    let get = |model| {
        req.heads
            .get(model)
            .map(|config| profile(row, model, config, req.experimental_preview_opt_in))
            .transpose()
    };
    Ok(TrackProfiles {
        genre: get("genre")?,
        moodtheme: get("moodtheme")?,
    })
}

fn plan_head(
    p: Option<ProfileRef<'_>>,
    config: Option<&HeadConfig>,
) -> Result<Option<HeadMetric>, &'static str> {
    match (p, config) {
        (None, None) => Ok(None),
        (Some(p), Some(config)) => Ok(Some(HeadMetric {
            model_key: config.expected_model_key.clone(),
            labels: p.labels.to_vec(),
            metric: ProfileMetric::parse(&config.metric)?,
            weight: config.weight,
        })),
        _ => Err("required_head_missing"),
    }
}

fn retrieve(req: &Request) -> Result<Report<'_>, &'static str> {
    let start = Instant::now();
    if req.schema != "essentia-composite-retrieval-v1"
        || req.mode != "offline_research"
        || !req.private_retrieval_opt_in
        || !req.closed_snapshot_opt_in
        || !(1..=32).contains(&req.anchor_track_files.len())
        || !(1..=250_000).contains(&req.eligible_track_files.len())
        || req.heads.is_empty()
        || req
            .heads
            .keys()
            .any(|m| !matches!(m.as_str(), "genre" | "moodtheme"))
    {
        return Err("unsupported_composite_request");
    }
    for config in req.heads.values() {
        if !valid_key(&config.expected_model_key)
            || !config.weight.is_finite()
            || config.weight <= 0.0
            || config.weight > 1.0
        {
            return Err("invalid_head_configuration");
        }
        ProfileMetric::parse(&config.metric)?;
    }
    let mut keys = HashSet::new();
    for key in &req.anchor_track_files {
        if !valid_key(key) {
            return Err("invalid_anchor_key");
        }
        keys.insert(key.as_str());
    }
    let distinct_anchors = keys.len();
    for key in &req.eligible_track_files {
        if !valid_key(key) || !keys.insert(key.as_str()) {
            return Err("duplicate_or_invalid_eligible_key");
        }
    }
    drop(keys);

    let mut best = ExactTopK::new(req.top_k)?;
    let path = Path::new(&req.feature_database);
    closed_file(path)?;
    let reader = PinnedFeatureReader::open(path).map_err(|_| "snapshot_open_failed")?;
    let models = req.heads.keys().cloned().collect::<Vec<_>>().join(",");
    let rows = reader
        .inspect(
            &req.anchor_track_files,
            &models,
            req.experimental_preview_opt_in,
        )
        .map_err(|_| "anchor_lookup_failed")?;
    if rows.len() != req.anchor_track_files.len()
        || rows
            .iter()
            .zip(&req.anchor_track_files)
            .any(|(r, k)| r.track_file != *k)
    {
        return Err("anchor_lookup_misaligned");
    }
    let anchors = rows
        .iter()
        .map(|r| profiles(r, req))
        .collect::<Result<Vec<_>, _>>()?;
    let first = anchors[0];
    let plan = MetricPlan::new(
        plan_head(first.genre, req.heads.get("genre"))?,
        plan_head(first.moodtheme, req.heads.get("moodtheme"))?,
    )?;
    for a in &anchors {
        plan.pair_cost(*a, *a)?;
    }

    let mut scored = 0;
    let mut unavailable = BTreeMap::new();
    for (batch_index, batch) in req.eligible_track_files.chunks(256).enumerate() {
        let candidates = reader
            .inspect(batch, &models, req.experimental_preview_opt_in)
            .map_err(|_| "candidate_lookup_failed")?;
        if candidates.len() != batch.len() {
            return Err("candidate_lookup_misaligned");
        }
        for (i, (row, key)) in candidates.iter().zip(batch).enumerate() {
            if row.track_file != *key {
                return Err("candidate_lookup_misaligned");
            }
            let cost = profiles(row, req).and_then(|p| plan.mean_context_cost(&anchors, p));
            match cost {
                Ok(cost) => {
                    best.offer(batch_index * 256 + i, 1.0 - cost)?;
                    scored += 1;
                }
                Err(reason) => *unavailable.entry(reason).or_insert(0) += 1,
            }
        }
    }
    drop(reader);
    closed_file(path)?;
    Ok(Report {
        schema: "essentia-composite-retrieval-result-v1",
        composite: COMPOSITE_VERSION,
        context: CONTEXT_VERSION,
        heads: &req.heads,
        anchor_occurrences: anchors.len(),
        distinct_anchors,
        eligible_count: req.eligible_track_files.len(),
        scored_count: scored,
        unavailable_counts: unavailable,
        requested_top_k: req.top_k,
        results: best
            .finish()
            .into_iter()
            .map(|n| NeighborResult {
                eligible_ordinal: n.ordinal,
                cost: 1.0 - n.score,
            })
            .collect(),
        elapsed_millis: start.elapsed().as_millis(),
        production_metric_selected: false,
        source_bytes_verified: false,
        source_provenance_verified: false,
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
            eprintln!("Offline composite retrieval refused: {reason}");
            ExitCode::from(2)
        }
    }
}
