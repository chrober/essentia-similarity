"""Reference full sort vs actual native multi-head retrieval, current analyser DDL."""
import hashlib
import json
import math
import os
from pathlib import Path
import sqlite3
import struct
import subprocess
import tempfile
import unittest
from contextlib import closing
from test_analyser_schema import ddl


def cc(a, b):
    x = [v - sum(a) / len(a) for v in a]
    y = [v - sum(b) / len(b) for v in b]
    return (1 + sum(i*j for i, j in zip(x, y)) /
            math.sqrt(sum(i*i for i in x)*sum(j*j for j in y))) / 2


def jaccard(a, b):
    return sum(map(min, a, b)) / sum(map(max, a, b))


class CompositeRetrievalTest(unittest.TestCase):
    def test_exact_context_and_coverage(self):
        source = Path(os.environ["ESSENTIA_ANALYSER_SOURCE"])
        binary = Path(os.environ["ESSENTIA_COMPOSITE_BIN"]).resolve(strict=True)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dbpath = root / "features.db"
            data = {}

            def put(db, key, model, n, seed, pin=None):
                pin = pin or model + "-pin"
                values = [((i * (seed % 13 + 1) + seed * 17) % 97 + 1) / 100
                          for i in range(n)]
                raw = struct.pack("<" + "f"*n, *values)
                data[key, model] = struct.unpack("<" + "f"*n, raw)
                cap = "genre" if model == "genre" else "mood_theme"
                db.execute(
                    """INSERT INTO feature_tracks(track_file,model_id,capability,
                       audio_sha256,model_key,scores_f32_le,patches_analyzed)
                       VALUES(?,?,?,?,?,?,1)""",
                    (key, model, cap, "a"*64, pin, raw),
                )
                db.execute("INSERT INTO feature_track_state VALUES(?,?,10,1,?)",
                           (key, model, pin))

            keys = [f"private-{i}" for i in range(600)]
            with closing(sqlite3.connect(dbpath)) as db:
                db.executescript(ddl(source, "storage.rs"))
                db.executescript(ddl(source, "scan_history.rs"))
                db.execute("PRAGMA user_version=3")
                for m, n in [("genre", 87), ("moodtheme", 56)]:
                    for pin in (m+"-pin", m+"-other"):
                        db.execute("INSERT INTO feature_models VALUES(?,?,?,?,?,?,?,0)",
                                   (pin, "fixture", "fixture", "{}", "pre", "mean",
                                    json.dumps([f"L{i}" for i in range(n)])))
                    for key, seed in [("seed-a", 4), ("seed-b", 19), ("outside", 4)]:
                        put(db, key, m, n, seed)
                    for i, key in enumerate(keys):
                        if i == 10 and m == "moodtheme":
                            continue
                        put(db, key, m, n, i+30,
                            m+"-other" if i == 11 and m == "genre" else None)
                    db.execute("UPDATE feature_tracks SET scores_f32_le=X'00000000' "
                               "WHERE track_file='private-12' AND model_id=?", (m,))
                db.commit()

            before = hashlib.sha256(dbpath.read_bytes()).digest()
            req = {
                "schema": "essentia-composite-retrieval-v1",
                "mode": "offline_research",
                "private_retrieval_opt_in": True,
                "closed_snapshot_opt_in": True,
                "experimental_preview_opt_in": True,
                "feature_database": str(dbpath),
                "anchor_track_files": ["seed-a", "seed-b", "seed-a"],
                "heads": {
                    "genre": {"expected_model_key": "genre-pin",
                              "metric": "affine_centered_cosine_v1", "weight": 0.75},
                    "moodtheme": {"expected_model_key": "moodtheme-pin",
                                  "metric": "weighted_jaccard_v1", "weight": 0.25},
                },
                "top_k": 600,
                "eligible_track_files": keys,
            }
            inp = root / "request.json"

            def run(name, ok=True):
                inp.write_text(json.dumps(req), encoding="utf-8")
                dest = root / name
                p = subprocess.run([str(binary), "--request", str(inp),
                                    "--private-report", str(dest)],
                                   capture_output=True, timeout=30)
                self.assertEqual(p.returncode == 0, ok, p.stderr)
                if not ok:
                    self.assertFalse(dest.exists())
                    return
                raw = dest.read_text(encoding="utf-8")
                self.assertNotIn("private-", raw)
                self.assertNotIn("seed-a", raw)
                self.assertNotIn("features.db", raw)
                return json.loads(raw)

            report = run("all.json")
            self.assertEqual(report["anchor_occurrences"], 3)
            self.assertEqual(report["distinct_anchors"], 2)
            self.assertEqual(report["scored_count"], 597)
            self.assertEqual(report["unavailable_counts"], {
                "feature_row_missing": 1, "feature_model_fingerprint_mismatch": 1,
                "invalid_feature_row": 1,
            })
            expected = {}
            for i, key in enumerate(keys):
                if i in (10, 11, 12):
                    continue
                expected[i] = sum(
                    0.75 * (1-cc(data[a, "genre"], data[key, "genre"])) +
                    0.25 * (1-jaccard(data[a, "moodtheme"], data[key, "moodtheme"]))
                    for a in req["anchor_track_files"]
                ) / 3
            results = report["results"]
            self.assertEqual(set(expected), {r["eligible_ordinal"] for r in results})
            for r in results:
                self.assertAlmostEqual(r["cost"], expected[r["eligible_ordinal"]], places=10)
            # Independent full-sort costs, permitting numerical ties within tolerance.
            self.assertEqual(len(results), len(expected))
            for actual, ref in zip(results, sorted(expected.values())):
                self.assertAlmostEqual(actual["cost"], ref, places=10)
            req["top_k"] = 20
            self.assertEqual(run("top.json")["results"], results[:20])
            req["anchor_track_files"] = ["seed-a"]
            single = run("single.json")
            for r in single["results"]:
                k = keys[r["eligible_ordinal"]]
                self.assertAlmostEqual(r["cost"],
                    0.75*(1-cc(data["seed-a", "genre"], data[k, "genre"])) +
                    0.25*(1-jaccard(data["seed-a", "moodtheme"], data[k, "moodtheme"])),
                    places=10)
            req["experimental_preview_opt_in"] = False
            run("preview-refused.json", False)
            req["experimental_preview_opt_in"] = True
            req["anchor_track_files"] = ["seed-a", "missing"]
            run("missing-anchor.json", False)
            req["anchor_track_files"] = ["seed-a"]
            req["closed_snapshot_opt_in"] = False
            run("closed-refused.json", False)
            req["closed_snapshot_opt_in"] = True
            req["eligible_track_files"] = ["seed-a"]
            run("seed-excluded.json", False)
            req["eligible_track_files"] = keys
            companion = Path(str(dbpath) + "-wal")
            companion.touch()
            try:
                run("wal-refused.json", False)
            finally:
                companion.unlink()
            self.assertEqual(hashlib.sha256(dbpath.read_bytes()).digest(), before)
            self.assertFalse(report["production_metric_selected"])


if __name__ == "__main__":
    unittest.main()
