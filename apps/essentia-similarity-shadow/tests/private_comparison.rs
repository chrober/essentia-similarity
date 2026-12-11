use rusqlite::{params, Connection};
use serde_json::{json, Value};
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

static NEXT_FIXTURE: AtomicU64 = AtomicU64::new(0);

struct Fixture(PathBuf);

impl Fixture {
    fn new() -> Self {
        let stamp = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        let serial = NEXT_FIXTURE.fetch_add(1, Ordering::Relaxed);
        let dir = std::env::temp_dir().join(format!(
            "essentia-private-comparison-{}-{stamp}-{serial}",
            std::process::id()
        ));
        fs::create_dir(&dir).unwrap();
        let conn = Connection::open(dir.join("features.sqlite")).unwrap();
        conn.execute_batch(
            "PRAGMA user_version=3;
             CREATE TABLE feature_models (
                model_key TEXT PRIMARY KEY, preprocessing_version TEXT NOT NULL,
                aggregation TEXT NOT NULL, classes_json TEXT NOT NULL,
                validated_against_essentia INTEGER NOT NULL
             );
             CREATE TABLE feature_tracks (
                track_file TEXT NOT NULL, model_id TEXT NOT NULL,
                capability TEXT NOT NULL, model_key TEXT NOT NULL,
                scores_f32_le BLOB NOT NULL,
                PRIMARY KEY(track_file, model_id)
             );",
        )
        .unwrap();
        for (model, capability, dimensions, key, validated) in [
            ("genre", "genre", 87, "genre-fixture", 1),
            ("moodtheme", "mood_theme", 56, "mood-fixture", 0),
        ] {
            let labels: Vec<_> = (0..dimensions).map(|i| format!("label{i}")).collect();
            conn.execute(
                "INSERT INTO feature_models VALUES (?1,'prep','mean',?2,?3)",
                params![key, serde_json::to_string(&labels).unwrap(), validated],
            )
            .unwrap();
            for (track, shift) in [
                ("private-anchor.flac", 0),
                ("private-a.flac", 5),
                ("private-b.flac", 0),
                ("private-c.flac", 0),
            ] {
                let bytes: Vec<u8> = (0..dimensions)
                    .flat_map(|i| (0.05_f32 + ((i + shift) * 13 % 47) as f32 / 50.0).to_le_bytes())
                    .collect();
                conn.execute(
                    "INSERT INTO feature_tracks VALUES (?1,?2,?3,?4,?5)",
                    params![track, model, capability, key, bytes],
                )
                .unwrap();
            }
        }
        Self(dir)
    }

    fn request(&self) -> Value {
        json!({
            "schema": "essentia-private-profile-comparison-v1",
            "mode": "shadow_only",
            "private_scores_opt_in": true,
            "experimental_preview_opt_in": true,
            "feature_database": self.0.join("features.sqlite"),
            "anchor_track_file": "private-anchor.flac",
            "genre_model_key": "genre-fixture",
            "moodtheme_model_key": "mood-fixture",
            "candidates": [
                {"candidate_id":"private-C","track_file":"private-c.flac","baseline_rank":2,"admitted_by_host":true},
                {"candidate_id":"private-A","track_file":"private-a.flac","baseline_rank":0,"admitted_by_host":true},
                {"candidate_id":"private-B","track_file":"private-b.flac","baseline_rank":1,"admitted_by_host":true}
            ]
        })
    }

    fn run(&self, req: &Value, dest: &Path) -> Output {
        let path = self.0.join("request.json");
        fs::write(&path, serde_json::to_vec(req).unwrap()).unwrap();
        Command::new(env!("CARGO_BIN_EXE_essentia-similarity-shadow"))
            .arg("--compare-request")
            .arg(path)
            .arg("--private-report")
            .arg(dest)
            .output()
            .unwrap()
    }
}

impl Drop for Fixture {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn read_report(path: &Path) -> Value {
    serde_json::from_slice(&fs::read(path).unwrap()).unwrap()
}

#[test]
fn paired_heads_all_metrics_and_deterministic_ranks_are_private() {
    let f = Fixture::new();
    let dest = f.0.join("private.json");
    let before = fs::read(f.0.join("features.sqlite")).unwrap();
    let result = f.run(&f.request(), &dest);
    assert!(result.status.success(), "{:?}", result.stderr);
    assert_eq!(
        String::from_utf8_lossy(&result.stdout).trim(),
        "Private research report created for 3 candidates"
    );
    assert!(result.stderr.is_empty());
    let report = read_report(&dest);
    assert_eq!(report["candidate_count"], 3);
    assert_eq!(report["production_metric_selected"], false);
    assert_eq!(report["playlist_or_queue_mutated"], false);
    let heads = report["heads"].as_array().unwrap();
    assert_eq!(heads.len(), 2);
    assert_eq!(heads[0]["anchor_status"], "validated");
    assert_eq!(heads[1]["anchor_status"], "experimental");
    for head in heads {
        let metrics = head["metrics"].as_array().unwrap();
        assert_eq!(metrics.len(), 8);
        for metric in metrics {
            assert_eq!(metric["scored_count"], 3);
            assert_eq!(metric["complete_pool"], true);
            assert_eq!(metric["candidates"][0]["baseline_rank"], 0);
            assert_eq!(metric["candidates"][1]["baseline_rank"], 1);
            assert_eq!(metric["candidates"][2]["baseline_rank"], 2);
            let b = &metric["candidates"][1];
            let c = &metric["candidates"][2];
            assert_eq!(b["score"], c["score"]);
            assert!(b["shadow_rank"].as_u64().unwrap() < c["shadow_rank"].as_u64().unwrap());
        }
    }
    let raw = fs::read_to_string(&dest).unwrap();
    for secret in [
        "private-anchor.flac",
        "private-a.flac",
        "private-A",
        "features.sqlite",
    ] {
        assert!(!raw.contains(secret));
    }
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        assert_eq!(
            fs::metadata(&dest).unwrap().permissions().mode() & 0o777,
            0o600
        );
    }
    assert_eq!(fs::read(f.0.join("features.sqlite")).unwrap(), before);
    assert!(!f.run(&f.request(), &dest).status.success());
    assert_eq!(fs::read_to_string(&dest).unwrap(), raw);
    assert!(!f
        .run(&f.request(), &f.0.join("features.sqlite"))
        .status
        .success());
    assert_eq!(fs::read(f.0.join("features.sqlite")).unwrap(), before);
}

#[test]
fn missing_and_unvalidated_evidence_is_not_zero_or_a_partial_ranking() {
    let f = Fixture::new();
    let conn = Connection::open(f.0.join("features.sqlite")).unwrap();
    conn.execute(
        "DELETE FROM feature_tracks WHERE track_file='private-b.flac' AND model_id='genre'",
        [],
    )
    .unwrap();
    drop(conn);
    let mut req = f.request();
    req["experimental_preview_opt_in"] = json!(false);
    let dest = f.0.join("coverage.json");
    assert!(f.run(&req, &dest).status.success());
    let report = read_report(&dest);
    for metric in report["heads"][0]["metrics"].as_array().unwrap() {
        assert_eq!(metric["scored_count"], 2);
        assert_eq!(metric["complete_pool"], false);
        assert!(metric["candidates"][1]["score"].is_null());
        assert_eq!(
            metric["candidates"][1]["unavailable_reason"],
            "feature_row_missing"
        );
        assert!(metric["candidates"][0]["score"].is_number());
        for candidate in metric["candidates"].as_array().unwrap() {
            assert!(candidate["shadow_rank"].is_null());
        }
    }
    for metric in report["heads"][1]["metrics"].as_array().unwrap() {
        assert_eq!(metric["scored_count"], 0);
        assert_eq!(
            metric["candidates"][0]["unavailable_reason"],
            "reference_validation_missing"
        );
    }
    req["genre_model_key"] = json!("incorrect-model");
    let dest = f.0.join("wrong-model.json");
    assert!(f.run(&req, &dest).status.success());
    assert_eq!(
        read_report(&dest)["heads"][0]["anchor_status"],
        "feature_model_fingerprint_mismatch"
    );
}

#[test]
fn explicit_opt_in_and_verified_pool_are_required() {
    let f = Fixture::new();
    let dest = f.0.join("refused.json");
    let mut req = f.request();
    req["private_scores_opt_in"] = json!(false);
    assert!(!f.run(&req, &dest).status.success());
    assert!(!dest.exists());
    req["private_scores_opt_in"] = json!(true);
    req["candidates"][0]["admitted_by_host"] = json!(false);
    assert!(!f.run(&req, &dest).status.success());
    assert!(!dest.exists());
    req["candidates"][0]["admitted_by_host"] = json!(true);
    req["candidates"][0]["track_file"] = json!("private-anchor.flac");
    assert!(!f.run(&req, &dest).status.success());
    assert!(!dest.exists());
}
