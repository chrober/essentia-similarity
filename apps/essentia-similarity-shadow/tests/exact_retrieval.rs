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
            "essentia-exact-retrieval-{}-{stamp}-{serial}",
            std::process::id()
        ));
        fs::create_dir(&dir).unwrap();
        let mut conn = Connection::open(dir.join("features.sqlite")).unwrap();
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
        let tx = conn.transaction().unwrap();
        let labels: Vec<_> = (0..87).map(|i| format!("label{i}")).collect();
        let label_json = serde_json::to_string(&labels).unwrap();
        for (key, validated) in [("fixture-model", 1), ("wrong-model", 1)] {
            tx.execute(
                "INSERT INTO feature_models VALUES (?1,'prep','mean',?2,?3)",
                params![key, label_json, validated],
            )
            .unwrap();
        }
        let profile = |same: bool| -> Vec<u8> {
            (0..87)
                .flat_map(|i| {
                    let x = if i == 0 {
                        if same {
                            0.9_f32
                        } else {
                            0.1_f32
                        }
                    } else if i == 1 {
                        if same {
                            0.1_f32
                        } else {
                            0.9_f32
                        }
                    } else {
                        0.05_f32
                    };
                    x.to_le_bytes()
                })
                .collect()
        };
        let add = |key: &str, model: &str, bytes: Vec<u8>| {
            tx.execute(
                "INSERT INTO feature_tracks VALUES (?1,'genre','genre',?2,?3)",
                params![key, model, bytes],
            )
            .unwrap();
        };
        add("private-seed.flac", "fixture-model", profile(true));
        for i in 0..600 {
            if i == 10 {
                continue;
            }
            let key = format!("private-track-{i}.flac");
            let model = if i == 11 {
                "wrong-model"
            } else {
                "fixture-model"
            };
            let bytes = if i == 12 {
                vec![0; 4]
            } else {
                profile(matches!(i, 0 | 256 | 511))
            };
            add(&key, model, bytes);
        }
        // A perfect match outside the explicit eligibility universe.
        add("not-eligible.flac", "fixture-model", profile(true));
        tx.commit().unwrap();
        Self(dir)
    }

    fn request(&self) -> Value {
        json!({
            "schema": "essentia-exact-eligible-retrieval-v1",
            "mode": "offline_research",
            "private_retrieval_opt_in": true,
            "experimental_preview_opt_in": false,
            "feature_database": self.0.join("features.sqlite"),
            "anchor_track_file": "private-seed.flac",
            "model_id": "genre",
            "expected_model_key": "fixture-model",
            "metric": "affine_centered_cosine_v1",
            "top_k": 3,
            "eligible_track_files": (0..600).map(|i| format!("private-track-{i}.flac")).collect::<Vec<_>>(),
        })
    }

    fn run(&self, req: &Value, dest: &Path) -> Output {
        let path = self.0.join("request.json");
        fs::write(&path, serde_json::to_vec(req).unwrap()).unwrap();
        Command::new(env!("CARGO_BIN_EXE_essentia-exact-retrieval"))
            .arg("--request")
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
fn independent_exact_search_across_batches_keeps_coverage_and_never_admits_other_tracks() {
    let f = Fixture::new();
    let before = fs::read(f.0.join("features.sqlite")).unwrap();
    let mut req = f.request();
    for metric in [
        "affine_cosine_v1",
        "affine_centered_cosine_v1",
        "weighted_jaccard_v1",
    ] {
        req["metric"] = json!(metric);
        let dest = f.0.join(format!("{metric}.json"));
        let out = f.run(&req, &dest);
        assert!(out.status.success(), "{:?}", out.stderr);
        assert_eq!(
            String::from_utf8_lossy(&out.stdout).trim(),
            "Private retrieval report created for 600 eligible keys"
        );
        let report = read_report(&dest);
        assert_eq!(report["anchor_status"], "validated");
        assert_eq!(report["eligible_count"], 600);
        assert_eq!(report["scored_count"], 597);
        assert_eq!(report["unavailable_counts"]["feature_row_missing"], 1);
        assert_eq!(
            report["unavailable_counts"]["feature_model_fingerprint_mismatch"],
            1
        );
        assert_eq!(report["unavailable_counts"]["invalid_feature_row"], 1);
        assert_eq!(report["production_metric_selected"], false);
        assert_eq!(report["playlist_or_queue_mutated"], false);
        let ordinals: Vec<_> = report["results"]
            .as_array()
            .unwrap()
            .iter()
            .map(|r| r["eligible_ordinal"].as_u64().unwrap())
            .collect();
        assert_eq!(ordinals, vec![0, 256, 511]);
        let raw = fs::read_to_string(&dest).unwrap();
        assert!(!raw.contains(".flac"));
        assert!(!raw.contains("features.sqlite"));
        assert!(!f.run(&req, &dest).status.success());
        assert_eq!(fs::read_to_string(&dest).unwrap(), raw);
    }
    assert_eq!(fs::read(f.0.join("features.sqlite")).unwrap(), before);
}

#[test]
fn missing_anchor_and_unvalidated_head_are_explicit_and_never_substituted() {
    let f = Fixture::new();
    let mut req = f.request();
    req["anchor_track_file"] = json!("absent.flac");
    let dest = f.0.join("absent.json");
    assert!(f.run(&req, &dest).status.success());
    let report = read_report(&dest);
    assert_eq!(report["anchor_status"], "feature_row_missing");
    assert_eq!(report["scored_count"], 0);
    assert_eq!(report["unavailable_counts"]["anchor_unavailable"], 600);
    assert_eq!(report["results"], json!([]));
    let conn = Connection::open(f.0.join("features.sqlite")).unwrap();
    conn.execute("UPDATE feature_models SET validated_against_essentia=0", [])
        .unwrap();
    drop(conn);
    req["anchor_track_file"] = json!("private-seed.flac");
    let dest = f.0.join("unvalidated.json");
    assert!(f.run(&req, &dest).status.success());
    assert_eq!(
        read_report(&dest)["anchor_status"],
        "reference_validation_missing"
    );
    req["experimental_preview_opt_in"] = json!(true);
    let dest = f.0.join("experimental.json");
    assert!(f.run(&req, &dest).status.success());
    assert_eq!(read_report(&dest)["anchor_status"], "experimental");
}

#[test]
fn rejects_duplicate_seed_and_missing_opt_in() {
    let f = Fixture::new();
    let dest = f.0.join("refused.json");
    let mut req = f.request();
    req["private_retrieval_opt_in"] = json!(false);
    assert!(!f.run(&req, &dest).status.success());
    assert!(!dest.exists());
    req["private_retrieval_opt_in"] = json!(true);
    req["eligible_track_files"][1] = json!("private-track-0.flac");
    assert!(!f.run(&req, &dest).status.success());
    req["eligible_track_files"][1] = json!("private-seed.flac");
    assert!(!f.run(&req, &dest).status.success());
    assert!(!dest.exists());
}
