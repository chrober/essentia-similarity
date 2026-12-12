//! Offline, private pair/triplet component extraction, not a learned metric.
use essentia_feature_store::{ModelLookup, PinnedFeatureReader, TrackFeatureLookup};
use essentia_similarity_core::research::{profile_similarity, ProfileMetric};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, BTreeSet};
use std::fs::{File, OpenOptions};
use std::io::{Read, Write};
use std::path::Path;
use std::process::ExitCode;

type Failure = &'static str;
const MAX_ROWS: usize = 10_000;
const LIMIT: u64 = 32 * 1024 * 1024;

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Head {
    model_key: String,
    labels: Vec<String>,
    preprocessing_version: String,
    aggregation: String,
    metrics: Vec<String>,
}

#[derive(Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
enum Comparison {
    Pair { a: usize, b: usize },
    Triplet { a: usize, b: usize, c: usize },
}

impl Comparison {
    fn edges(&self) -> Vec<(&'static str, usize, usize)> {
        match *self {
            Self::Pair { a, b } => vec![("ab", a, b)],
            Self::Triplet { a, b, c } => vec![("ab", a, b), ("ac", a, c), ("bc", b, c)],
        }
    }

    fn kind(&self) -> &'static str {
        match self {
            Self::Pair { .. } => "pair",
            Self::Triplet { .. } => "triplet",
        }
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    schema: String,
    private_evaluation_opt_in: bool,
    closed_snapshot_opt_in: bool,
    experimental_preview_opt_in: bool,
    feature_database: String,
    generation_sha256: String,
    source_provenance: String,
    evaluation_manifest_sha256: String,
    heads: BTreeMap<String, Head>,
    tracks: Vec<String>,
    comparisons: Vec<Comparison>,
}

#[derive(Serialize)]
struct Component {
    cost: Option<f64>,
    left_issue: Option<Failure>,
    right_issue: Option<Failure>,
    metric_issue: Option<Failure>,
}

#[derive(Serialize)]
struct Edge {
    role: &'static str,
    components: BTreeMap<String, Component>,
}

#[derive(Serialize)]
struct Row {
    ordinal: usize,
    kind: &'static str,
    edges: Vec<Edge>,
}

#[derive(Default, Serialize)]
struct Coverage {
    requested_edges: usize,
    available_edges: usize,
    complete_comparisons: usize,
    unavailable_edges: BTreeMap<Failure, usize>,
}

#[derive(Serialize)]
struct Summary {
    schema: &'static str,
    comparison_count: usize,
    pair_count: usize,
    triplet_count: usize,
    complete_comparisons_all_components: usize,
    components: BTreeMap<String, Coverage>,
    source_bytes_verified: bool,
    source_provenance_verified: bool,
    production_metric_selected: bool,
}

#[derive(Serialize)]
struct PrivateReport<'a> {
    schema: &'static str,
    generation_sha256: &'a str,
    request_sha256: String,
    source_provenance: &'a str,
    evaluation_manifest_sha256: &'a str,
    evaluation_manifest_bytes_verified: bool,
    experimental_preview_opt_in: bool,
    heads: &'a BTreeMap<String, Head>,
    rows: Vec<Row>,
}

fn valid_key(s: &str) -> bool {
    !s.is_empty() && s.len() <= 4096 && !s.contains('\0')
}

fn closed_file(path: &Path) -> Result<(), Failure> {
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

fn file_digest(path: &Path) -> Result<String, Failure> {
    let mut file = File::open(path).map_err(|_| "snapshot_hash_failed")?;
    let mut hash = Sha256::new();
    let mut buffer = [0_u8; 64 * 1024];
    loop {
        let n = file.read(&mut buffer).map_err(|_| "snapshot_hash_failed")?;
        if n == 0 {
            break;
        }
        hash.update(&buffer[..n]);
    }
    Ok(format!("{:x}", hash.finalize()))
}

fn valid_digest(s: &str) -> bool {
    s.len() == 64
        && s.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

fn validate(req: &Request) -> Result<(), Failure> {
    if req.schema != "essentia-component-evaluation-v1"
        || !req.private_evaluation_opt_in
        || !req.closed_snapshot_opt_in
        || !valid_key(&req.source_provenance)
        || !valid_digest(&req.generation_sha256)
        || !valid_digest(&req.evaluation_manifest_sha256)
        || !(1..=MAX_ROWS).contains(&req.tracks.len())
        || !(1..=MAX_ROWS).contains(&req.comparisons.len())
        || req.heads.is_empty()
    {
        return Err("invalid_evaluation_request");
    }
    let mut keys = BTreeSet::new();
    for key in &req.tracks {
        if !valid_key(key) || !keys.insert(key) {
            return Err("invalid_or_duplicate_track_key");
        }
    }
    for (name, head) in &req.heads {
        let dim = match name.as_str() {
            "genre" => 87,
            "moodtheme" => 56,
            _ => return Err("unsupported_head"),
        };
        if !valid_key(&head.model_key)
            || !valid_key(&head.preprocessing_version)
            || !valid_key(&head.aggregation)
            || head.labels.len() != dim
            || head.labels.iter().any(|s| !valid_key(s))
            || head.labels.iter().collect::<BTreeSet<_>>().len() != dim
            || !(1..=8).contains(&head.metrics.len())
            || head.metrics.iter().collect::<BTreeSet<_>>().len() != head.metrics.len()
        {
            return Err("invalid_head_configuration");
        }
        for metric in &head.metrics {
            ProfileMetric::parse(metric)?;
        }
    }
    for comparison in &req.comparisons {
        for (_, a, b) in comparison.edges() {
            if a >= req.tracks.len() || b >= req.tracks.len() || a == b {
                return Err("invalid_comparison_roles");
            }
        }
    }
    Ok(())
}

fn admitted<'a>(h: &'a ModelLookup, pin: &Head, preview: bool) -> Result<&'a [f32], Failure> {
    match h.status {
        "validated" => {}
        "experimental" if preview => {}
        "missing" => return Err("feature_row_missing"),
        "invalid" => return Err("invalid_feature_row"),
        "unvalidated" | "experimental" => return Err("reference_validation_missing"),
        _ => return Err("unexpected_feature_status"),
    }
    if h.model_key.as_deref() != Some(pin.model_key.as_str()) {
        return Err("model_fingerprint_mismatch");
    }
    if h.preprocessing_version.as_deref() != Some(pin.preprocessing_version.as_str())
        || h.aggregation.as_deref() != Some(pin.aggregation.as_str())
    {
        return Err("preprocessing_or_aggregation_mismatch");
    }
    if h.labels.as_deref() != Some(pin.labels.as_slice()) {
        return Err("label_order_mismatch");
    }
    h.scores_f32.as_deref().ok_or("required_head_missing")
}

fn evaluate(
    req: &Request,
    request_sha256: String,
) -> Result<(PrivateReport<'_>, Summary), Failure> {
    validate(req)?;
    let path = Path::new(&req.feature_database);
    closed_file(path)?;
    if file_digest(path)? != req.generation_sha256 {
        return Err("generation_digest_mismatch");
    }
    let reader = PinnedFeatureReader::open(path).map_err(|_| "snapshot_open_failed")?;
    let models = req.heads.keys().cloned().collect::<Vec<_>>().join(",");
    let mut rows: Vec<TrackFeatureLookup> = Vec::new();
    for batch in req.tracks.chunks(256) {
        let found = reader
            .inspect(batch, &models, req.experimental_preview_opt_in)
            .map_err(|_| "feature_lookup_failed")?;
        if found.len() != batch.len() || found.iter().zip(batch).any(|(r, k)| &r.track_file != k) {
            return Err("feature_lookup_misaligned");
        }
        rows.extend(found);
    }
    let mut coverage = BTreeMap::<String, Coverage>::new();
    let mut output = Vec::new();
    let mut complete_all = 0;
    let mut pair_count = 0;
    for (ordinal, comparison) in req.comparisons.iter().enumerate() {
        let mut complete = BTreeMap::<String, bool>::new();
        let mut edges = Vec::new();
        if comparison.kind() == "pair" {
            pair_count += 1;
        }
        for (role, a, b) in comparison.edges() {
            let mut components = BTreeMap::new();
            for (name, pin) in &req.heads {
                let left = admitted(&rows[a].models[name], pin, req.experimental_preview_opt_in);
                let right = admitted(&rows[b].models[name], pin, req.experimental_preview_opt_in);
                for metric in &pin.metrics {
                    let key = format!("{name}:{metric}");
                    let mut component = Component {
                        cost: None,
                        left_issue: left.err(),
                        right_issue: right.err(),
                        metric_issue: None,
                    };
                    if let (Ok(x), Ok(y)) = (left, right) {
                        match profile_similarity(x, y, ProfileMetric::parse(metric)?) {
                            Ok(score) => component.cost = Some(1.0 - score),
                            Err(reason) => component.metric_issue = Some(reason),
                        }
                    }
                    let counts = coverage.entry(key.clone()).or_default();
                    counts.requested_edges += 1;
                    let present = component.cost.is_some();
                    *complete.entry(key.clone()).or_insert(true) &= present;
                    if present {
                        counts.available_edges += 1;
                    } else {
                        // Each reason is counted once per affected edge.
                        let reasons = [
                            component.left_issue,
                            component.right_issue,
                            component.metric_issue,
                        ];
                        for reason in reasons.into_iter().flatten().collect::<BTreeSet<_>>() {
                            *counts.unavailable_edges.entry(reason).or_insert(0) += 1;
                        }
                    }
                    components.insert(key, component);
                }
            }
            edges.push(Edge { role, components });
        }
        for (key, present) in &complete {
            if *present {
                coverage.get_mut(key).unwrap().complete_comparisons += 1;
            }
        }
        if complete.values().all(|v| *v) {
            complete_all += 1;
        }
        output.push(Row {
            ordinal,
            kind: comparison.kind(),
            edges,
        });
    }
    drop(reader);
    closed_file(path)?;
    if file_digest(path)? != req.generation_sha256 {
        return Err("generation_digest_mismatch");
    }
    Ok((
        PrivateReport {
            schema: "essentia-private-components-v1",
            generation_sha256: &req.generation_sha256,
            request_sha256,
            source_provenance: &req.source_provenance,
            evaluation_manifest_sha256: &req.evaluation_manifest_sha256,
            evaluation_manifest_bytes_verified: false,
            experimental_preview_opt_in: req.experimental_preview_opt_in,
            heads: &req.heads,
            rows: output,
        },
        Summary {
            schema: "essentia-component-coverage-v1",
            comparison_count: req.comparisons.len(),
            pair_count,
            triplet_count: req.comparisons.len() - pair_count,
            complete_comparisons_all_components: complete_all,
            components: coverage,
            source_bytes_verified: true,
            source_provenance_verified: false,
            production_metric_selected: false,
        },
    ))
}

fn write_new(path: &Path, data: &[u8]) -> Result<(), Failure> {
    let mut options = OpenOptions::new();
    options.write(true).create_new(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        options.mode(0o600);
    }
    let mut file = options.open(path).map_err(|_| "output_create_failed")?;
    if file.write_all(data).is_err() || file.sync_all().is_err() {
        drop(file);
        let _ = std::fs::remove_file(path);
        return Err("output_write_failed");
    }
    Ok(())
}

fn run(input: &Path, private: &Path, summary: &Path) -> Result<(), Failure> {
    if !private.is_absolute() || !summary.is_absolute() || private == summary {
        return Err("invalid_output_paths");
    }
    let mut bytes = Vec::new();
    File::open(input)
        .map_err(|_| "request_unreadable")?
        .take(LIMIT + 1)
        .read_to_end(&mut bytes)
        .map_err(|_| "request_unreadable")?;
    if bytes.len() as u64 > LIMIT {
        return Err("request_too_large");
    }
    let req: Request = serde_json::from_slice(&bytes).map_err(|_| "invalid_request_json")?;
    let (report, coverage) = evaluate(&req, format!("{:x}", Sha256::digest(&bytes)))?;
    let private_data = serde_json::to_vec(&report).map_err(|_| "serialization_failed")?;
    let summary_data = serde_json::to_vec_pretty(&coverage).map_err(|_| "serialization_failed")?;
    write_new(private, &private_data)?;
    if let Err(reason) = write_new(summary, &summary_data) {
        let _ = std::fs::remove_file(private);
        return Err(reason);
    }
    Ok(())
}

fn main() -> ExitCode {
    let args = std::env::args_os().collect::<Vec<_>>();
    if args.len() != 7
        || args[1] != "--request"
        || args[3] != "--private-report"
        || args[5] != "--coverage-report"
    {
        eprintln!(
            "Expected --request <file> --private-report <new-file> --coverage-report <new-file>"
        );
        return ExitCode::from(2);
    }
    match run(
        Path::new(&args[2]),
        Path::new(&args[4]),
        Path::new(&args[6]),
    ) {
        Ok(()) => {
            println!("Offline component evaluation completed");
            ExitCode::SUCCESS
        }
        Err(reason) => {
            eprintln!("Offline component evaluation refused: {reason}");
            ExitCode::from(2)
        }
    }
}
