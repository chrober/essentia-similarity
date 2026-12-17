"""Offline component extraction against pinned analyser DDL and independent costs."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import struct
import subprocess
import tempfile
import unittest
from contextlib import closing

from test_analyser_schema import ddl
from test_composite_retrieval import cc, jaccard


class ComponentEvaluationTest(unittest.TestCase):
    def test_pairs_triplets_missingness_and_generation(self):
        source = Path(os.environ["ESSENTIA_ANALYSER_SOURCE"])
        binary = Path(os.environ["ESSENTIA_COMPONENT_BIN"]).resolve(strict=True)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dbpath = root / "features.db"
            data = {}
            heads = {}
            with closing(sqlite3.connect(dbpath)) as db:
                db.executescript(ddl(source, "storage.rs"))
                db.executescript(ddl(source, "scan_history.rs"))
                db.execute("PRAGMA user_version=3")
                for m, n in [("genre", 87), ("moodtheme", 56)]:
                    labels = [f"L{i}" for i in range(n)]
                    heads[m] = {
                        "model_key": m + "-pin", "labels": labels,
                        "preprocessing_version": "pre", "aggregation": "mean",
                        "metrics": ["affine_centered_cosine_v1", "weighted_jaccard_v1"],
                    }
                    for pin in (m+"-pin", m+"-other"):
                        db.execute("INSERT INTO feature_models VALUES(?,?,?,?,?,?,?,0)",
                                   (pin, "fixture", "fixture", "{}", "pre", "mean",
                                    json.dumps(labels)))
                    for seed, key in enumerate(("Private-A", "Private-B", "Private-C",
                                                "Private-D"), 1):
                        if key == "Private-D" and m == "moodtheme":
                            continue
                        values = [((i * (seed+1) + seed * 17) % 97 + 1) / 100
                                  for i in range(n)]
                        raw = struct.pack("<" + "f"*n, *values)
                        data[key, m] = struct.unpack("<" + "f"*n, raw)
                        pin = m+"-other" if key == "Private-D" else m+"-pin"
                        cap = "genre" if m == "genre" else "mood_theme"
                        db.execute(
                            """INSERT INTO feature_tracks(track_file,model_id,capability,
                               audio_sha256,model_key,scores_f32_le,patches_analyzed)
                               VALUES(?,?,?,?,?,?,1)""",
                            (key, m, cap, "a"*64, pin, raw),
                        )
                        db.execute("INSERT INTO feature_track_state VALUES(?,?,10,1,?)",
                                   (key, m, pin))
                db.commit()

            digest = hashlib.sha256(dbpath.read_bytes()).hexdigest()
            tracks = ["Private-A", "Private-B", "Private-C", "Private-D", "private-a"]
            req = {
                "schema": "essentia-component-evaluation-v1",
                "private_evaluation_opt_in": True, "closed_snapshot_opt_in": True,
                "experimental_preview_opt_in": True,
                "feature_database": str(dbpath), "generation_sha256": digest,
                "source_provenance": "private-provenance-fixture",
                "evaluation_manifest_sha256": "b"*64,
                "heads": heads, "tracks": tracks,
                "comparisons": [
                    {"kind": "pair", "a": 0, "b": 1},
                    {"kind": "triplet", "a": 0, "b": 2, "c": 1},
                    {"kind": "triplet", "a": 0, "b": 3, "c": 4},
                ],
            }
            inp = root / "request.json"

            def run(name, ok=True):
                raw = json.dumps(req).encode()
                inp.write_bytes(raw)
                private = root / (name+"-private.json")
                coverage = root / (name+"-coverage.json")
                p = subprocess.run([str(binary), "--request", str(inp),
                                    "--private-report", str(private),
                                    "--coverage-report", str(coverage)],
                                   capture_output=True, timeout=30)
                self.assertEqual(p.returncode == 0, ok, p.stderr)
                if not ok:
                    self.assertFalse(private.exists())
                    self.assertFalse(coverage.exists())
                    return None
                summary_raw = coverage.read_text(encoding="utf-8")
                private_raw = private.read_text(encoding="utf-8")
                for key in tracks:
                    self.assertNotIn(key, summary_raw)
                    self.assertNotIn(key, private_raw)
                for token in (digest, "b"*64, "private-provenance-fixture", "genre-pin", "L0",
                              "features.db"):
                    self.assertNotIn(token, summary_raw)
                report = json.loads(private_raw)
                self.assertEqual(report["request_sha256"], hashlib.sha256(raw).hexdigest())
                return report, json.loads(summary_raw)

            report, summary = run("base")
            self.assertEqual(report["generation_sha256"], digest)
            self.assertEqual(report["evaluation_manifest_sha256"], "b"*64)
            self.assertFalse(report["evaluation_manifest_bytes_verified"])
            self.assertEqual(summary["comparison_count"], 3)
            self.assertEqual(summary["complete_comparisons_all_components"], 2)
            self.assertEqual([x["role"] for x in report["rows"][1]["edges"]],
                             ["ab", "ac", "bc"])
            for row, pairs in zip(report["rows"][:2], [[(0, 1)], [(0, 2), (0, 1), (2, 1)]]):
                for edge, (a, b) in zip(row["edges"], pairs):
                    for m in heads:
                        for metric, ref in [("affine_centered_cosine_v1", cc),
                                            ("weighted_jaccard_v1", jaccard)]:
                            v = edge["components"][m+":"+metric]
                            self.assertAlmostEqual(v["cost"],
                                1-ref(data[tracks[a], m], data[tracks[b], m]), places=10)
            bad = report["rows"][2]["edges"]
            self.assertEqual(bad[0]["components"]["genre:weighted_jaccard_v1"]["right_issue"],
                             "model_fingerprint_mismatch")
            self.assertEqual(bad[2]["components"]["moodtheme:weighted_jaccard_v1"]["left_issue"],
                             "feature_row_missing")
            self.assertEqual(bad[2]["components"]["moodtheme:weighted_jaccard_v1"]["right_issue"],
                             "feature_row_missing")
            for counts in summary["components"].values():
                self.assertEqual(counts["requested_edges"], 7)
                self.assertEqual(counts["available_edges"], 4)
                self.assertEqual(counts["complete_comparisons"], 2)
            req["experimental_preview_opt_in"] = False
            _, unavailable = run("no-preview")
            self.assertEqual(unavailable["complete_comparisons_all_components"], 0)
            req["experimental_preview_opt_in"] = True
            req["heads"]["genre"]["labels"][0:2] = ["L1", "L0"]
            _, mismatch = run("wrong-label-order")
            self.assertEqual(mismatch["components"]["genre:weighted_jaccard_v1"]
                             ["available_edges"], 0)
            req["evaluation_manifest_sha256"] = "invalid"
            run("invalid-manifest-digest", False)
            req["evaluation_manifest_sha256"] = "b"*64
            req["generation_sha256"] = "0"*64
            run("wrong-digest", False)
            req["generation_sha256"] = digest
            req["comparisons"][0]["b"] = 0
            run("self-pair", False)
            req["comparisons"][0]["b"] = 1
            companion = Path(str(dbpath)+"-wal")
            companion.touch()
            try:
                run("wal", False)
            finally:
                companion.unlink()
            self.assertEqual(hashlib.sha256(dbpath.read_bytes()).hexdigest(), digest)
            self.assertFalse(summary["source_provenance_verified"])
            self.assertFalse(summary["production_metric_selected"])


if __name__ == "__main__":
    unittest.main()
