"""Actual pinned analyser DDL, synthetic records, unchanged retrieval CLI."""
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import struct
import subprocess
import tempfile
import unittest
from contextlib import closing


def ddl(source, filename):
    text = (source / "src" / filename).read_text(encoding="utf-8")
    match = re.search(r'const SCHEMA: &str = r#"(.*?)"#;', text, re.S)
    if not match:
        raise AssertionError("Pinned analyser DDL not found")
    return match.group(1)


class AnalyserSchemaTest(unittest.TestCase):
    def test_current_rows_only_and_exact_model_pins(self):
        source = Path(os.environ["ESSENTIA_ANALYSER_SOURCE"])
        binary = Path(os.environ["ESSENTIA_RETRIEVAL_BIN"]).resolve(strict=True)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sidecar = root / "features.db"
            labels = json.dumps([f"L{i}" for i in range(87)])
            vector = struct.pack("<87f", *[i / 100 for i in range(87)])
            with closing(sqlite3.connect(sidecar)) as db:
                db.executescript(ddl(source, "storage.rs"))
                db.executescript(ddl(source, "scan_history.rs"))
                db.execute("PRAGMA user_version=3")
                for pin in ("genre-pin", "genre-other"):
                    db.execute(
                        "INSERT INTO feature_models VALUES(?,?,?,?,?,?,?,0)",
                        (pin, "fixture", "fixture", "{}", "pre", "mean", labels),
                    )
                for key, pin in [
                    ("seed", "genre-pin"),
                    ("retained", "genre-pin"),
                    ("current", "genre-pin"),
                    ("mixed", "genre-other"),
                ]:
                    db.execute(
                        """INSERT INTO feature_tracks(track_file,model_id,capability,
                           audio_sha256,model_key,scores_f32_le,patches_analyzed)
                           VALUES(?,'genre','genre',?,?,?,1)""",
                        (key, "a" * 64, pin, vector),
                    )
                    db.execute(
                        "INSERT INTO feature_track_state VALUES(?,'genre',10,1,?)",
                        (key, pin),
                    )
                db.execute(
                    "INSERT INTO analysis_runs(run_id,analyser_version,settings_json,model_keys_json) VALUES(1,'fixture','{}','{}')"
                )
                db.execute(
                    """INSERT INTO analysis_attempts(attempt_id,run_id,track_file,outcome)
                       VALUES(1,1,'retained','success'),(2,1,'retained','analysis_failed'),
                       (3,1,'retired','analysis_failed')"""
                )
                db.execute("INSERT INTO feature_attempt_links VALUES('retained','genre',1)")
                db.execute(
                    """INSERT INTO feature_decode_diagnostics(track_file,model_id,model_key,
                       policy,status,warning_count,stderr_lines)
                       VALUES('retained','genre','genre-pin','accept','accepted',1,1)"""
                )
                db.execute(
                    """INSERT INTO feature_retired_tracks(track_file,model_id,model_key,
                       capability,audio_sha256,scores_f32_le,patches_analyzed,analyzed_at,
                       retired_by_attempt_id,reason)
                       VALUES('retired','genre','genre-pin','genre',?,?,1,CURRENT_TIMESTAMP,3,'source_stat_changed')""",
                    ("a" * 64, vector),
                )
                db.commit()
            before = hashlib.sha256(sidecar.read_bytes()).digest()
            request = {
                "schema": "essentia-exact-eligible-retrieval-v1",
                "mode": "offline_research",
                "private_retrieval_opt_in": True,
                "experimental_preview_opt_in": False,
                "feature_database": str(sidecar),
                "anchor_track_file": "seed",
                "model_id": "genre",
                "expected_model_key": "genre-pin",
                "metric": "affine_centered_cosine_v1",
                "top_k": 5,
                "eligible_track_files": ["retained", "current", "mixed", "retired", "Current"],
            }
            req = root / "request.json"

            def run(name):
                req.write_text(json.dumps(request), encoding="utf-8")
                dest = root / name
                p = subprocess.run(
                    [str(binary), "--request", str(req), "--private-report", str(dest)],
                    capture_output=True, check=True, timeout=30,
                )
                self.assertFalse(p.stderr)
                return json.loads(dest.read_text(encoding="utf-8"))

            report = run("no-preview.json")
            self.assertEqual(report["anchor_status"], "reference_validation_missing")
            self.assertEqual(report["scored_count"], 0)
            request["experimental_preview_opt_in"] = True
            report = run("preview.json")
            self.assertEqual(report["anchor_status"], "experimental")
            self.assertEqual(report["scored_count"], 2)
            self.assertEqual(
                report["unavailable_counts"],
                {"feature_row_missing": 2, "feature_model_fingerprint_mismatch": 1},
            )
            self.assertEqual([r["eligible_ordinal"] for r in report["results"]], [0, 1])
            self.assertTrue(all(abs(r["score"] - 1) < 1e-10 for r in report["results"]))
            self.assertEqual(hashlib.sha256(sidecar.read_bytes()).digest(), before)
            self.assertFalse(report["production_metric_selected"])


if __name__ == "__main__":
    unittest.main()
