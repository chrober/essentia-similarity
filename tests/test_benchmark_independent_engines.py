import argparse
from contextlib import closing
import importlib.util
import json
import math
from pathlib import Path
import sqlite3
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "benchmark_independent_engines.py"
spec = importlib.util.spec_from_file_location("benchmark_engines", SCRIPT)
bm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bm)


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bliss = self.root / "private-bliss.sqlite"
        self.features = self.root / "private-features.sqlite"
        self.keys = ["private/alpha.flac", "private/beta.flac",
                     "private/gamma.flac", "private/delta.flac",
                     "private/feature-only.flac"]
        with closing(sqlite3.connect(self.bliss)) as con, con:
            columns = ", ".join(f'"{c}" REAL' for c in bm.BLISS_COLUMNS)
            con.execute(f"CREATE TABLE TracksV2(File TEXT, Ignore INTEGER, {columns})")
            placeholders = ",".join("?" for _ in range(25))
            for i, key in enumerate(self.keys[:-1]):
                con.execute(f"INSERT INTO TracksV2 VALUES ({placeholders})",
                            (key, 0, *([i / 10] * 23)))
            con.execute(f"INSERT INTO TracksV2 VALUES ({placeholders})",
                        ("private/ignored.flac", 1, *([0.0] * 23)))
        with closing(sqlite3.connect(self.features)) as con, con:
            con.executescript("""
                PRAGMA user_version=3;
                CREATE TABLE feature_models (
                    model_key TEXT PRIMARY KEY, preprocessing_version TEXT NOT NULL,
                    aggregation TEXT NOT NULL, classes_json TEXT NOT NULL,
                    validated_against_essentia INTEGER NOT NULL
                );
                CREATE TABLE feature_tracks (
                    track_file TEXT NOT NULL, model_id TEXT NOT NULL,
                    capability TEXT NOT NULL, model_key TEXT NOT NULL,
                    scores_f32_le BLOB NOT NULL, PRIMARY KEY(track_file, model_id)
                );
            """)
            for head, dim, capability in (("genre", 87, "genre"), ("moodtheme", 56, "mood_theme")):
                model = "private-model-" + head
                con.execute("INSERT INTO feature_models VALUES (?,?,?,?,?)",
                            (model, "prep", "mean", json.dumps([str(i) for i in range(dim)]), 1))
                for i, key in enumerate(self.keys):
                    if head == "moodtheme" and i == 2:
                        continue
                    v = [0.2 + ((j + i) % 7) / 10 for j in range(dim)]
                    con.execute("INSERT INTO feature_tracks VALUES (?,?,?,?,?)",
                                (key, head, capability, model, struct.pack("<" + "f" * dim, *v)))
        self.binary = ROOT / "target" / "debug" / (
            "essentia-exact-retrieval.exe" if sys.platform == "win32" else "essentia-exact-retrieval"
        )

    def args(self, **kw):
        base = dict(bliss_db=self.bliss, feature_db=self.features,
                    retrieval_binary=self.binary, output=self.root / "aggregate.json",
                    eligible_manifest=None, weights=None, genre_model_key=None,
                    moodtheme_model_key=None, seeds=2, seed=20261210, top_k=2,
                    timeout=30, experimental_preview_opt_in=False)
        return argparse.Namespace(**(base | kw))

    def test_static_geometry_and_catalog(self):
        weights = (2.0,) + (1.0,) * 22
        eligible, ignored, vectors, counts = bm.load_bliss(self.bliss, weights)
        self.assertEqual(len(eligible), 4)
        self.assertEqual(len(ignored), 1)
        self.assertEqual(counts["ignored"], 1)
        self.assertAlmostEqual(vectors[self.keys[1]][0], 0.2)
        top, count, status, ms = bm.bliss_search(self.keys[1],
                                                [self.keys[3], self.keys[0], self.keys[2]],
                                                vectors, 2)
        self.assertEqual(set(top), {1, 2})
        self.assertEqual((count, status), (3, "available"))
        self.assertGreaterEqual(ms, 0)

    def test_seeds_are_independent_of_order_and_coverage(self):
        self.assertEqual(bm.choose_seeds(self.keys, 3, 42),
                         bm.choose_seeds(list(reversed(self.keys)), 3, 42))
        self.assertEqual(len(set(bm.choose_seeds(self.keys, 5, 42))), 5)

    def test_tie_aware_spearman_and_unavailable(self):
        a = {0: 1.0, 1: 1.0, 2: 3.0, 3: 4.0}
        b = {0: 4.0, 1: 4.0, 2: 2.0, 3: 1.0}
        self.assertEqual(bm.midranks(a), {0: 1.5, 1: 1.5, 2: 3, 3: 4})
        self.assertAlmostEqual(bm.full_ranking_agreement(a, b, 4), -1)
        self.assertAlmostEqual(bm.full_ranking_agreement(a, a, 4), 1)
        self.assertIsNone(bm.full_ranking_agreement(a, {i: 1 for i in a}, 4))
        self.assertIsNone(bm.full_ranking_agreement(a, {0: 1, 1: 2, 2: 3}, 4))

    def test_fixed_fusion_orientation_ties_and_no_partial_inputs(self):
        sources = {
            bm.BLISS: {0: -9, 1: -4, 2: -1},
            bm.G_CC: {0: .1, 1: .6, 2: .9},
            bm.M_CC: {0: .8, 1: .5, 2: .2},
        }
        rank = bm.fusion_scores(sources, 3, "midrank",
                               ((bm.G_CC, .5), (bm.M_CC, .5)))
        self.assertEqual(rank, {0: .5, 1: .5, 2: .5})
        combined = bm.fusion_scores(sources, 3, "minmax",
                                    ((bm.BLISS, .5), (bm.G_CC, .25), (bm.M_CC, .25)))
        self.assertGreater(combined[2], combined[0])
        sources[bm.M_CC].pop(1)
        self.assertIsNone(bm.fusion_scores(sources, 3, "midrank",
                                          ((bm.G_CC, .5), (bm.M_CC, .5))))

    def test_interleave_fixed_unique_admissions_and_duplicates(self):
        rankings = {bm.BLISS: [0, 1, 2, 3, 4, 5],
                    bm.G_CC: [0, 2, 1, 3, 5, 4],
                    bm.M_CC: [0, 1, 4, 2, 3, 5]}
        schedule = bm.POOL_SCHEDULES["hybrid_interleave_v1"]
        pool = bm.interleaved_pool(rankings, schedule, 4)
        self.assertEqual(pool["pool"], [0, 2, 1, 4])
        self.assertEqual(pool["duplicate_draws"], 3)
        self.assertEqual(pool["source_admissions"], {bm.BLISS: 2, bm.G_CC: 1, bm.M_CC: 1})
        self.assertEqual(sum(pool["source_draws"].values()), 7)
        larger = bm.interleaved_pool(rankings, schedule, 6)
        self.assertEqual(larger["pool"][:4], pool["pool"])
        self.assertEqual(len(set(larger["pool"])), 6)
        self.assertIsNone(bm.interleaved_pool(rankings, schedule, 7))

    def test_candidate_budget_matched_targets_and_abstention(self):
        sources = {bm.BLISS: {0: 6, 1: 5, 2: 4, 3: 3, 4: 2, 5: 1},
                   bm.G_CC: {0: 6, 1: 4, 2: 5, 3: 3, 4: 1, 5: 2},
                   bm.M_CC: {0: 6, 1: 5, 2: 3, 3: 2, 4: 4, 5: 1}}
        row = bm.analyze_candidate_budgets(sources, 6, 2, [2, 4, 6, 7])
        report = bm.summarize_candidate_budgets([row, None], [2, 4, 6, 7], 2, 6)
        self.assertEqual(report["budgets"][0]["matched_queries"], 1)
        self.assertEqual(report["budgets"][0]["unavailable_queries"], 1)
        self.assertEqual(report["budgets"][-1]["matched_queries"], 0)
        self.assertTrue(all(x["admitted_unique_count"] == 4 for x in report["budgets"][1]["strategies"]))
        all_items = report["budgets"][2]["strategies"]
        self.assertTrue(all(t["recall_fraction"]["mean"] == 1 for p in all_items for t in p["targets"]))
        hybrid = report["budgets"][0]["strategies"][-1]
        genre = next(t for t in hybrid["targets"] if t["target"] == bm.G_CC)
        self.assertEqual(genre["paired_delta_vs_bliss_count"]["mean"], 1)
        sources[bm.G_CC].pop(0)
        self.assertIsNone(bm.analyze_candidate_budgets(sources, 6, 2, [2]))

    def test_native_full_ranking_fusion_preserves_topk(self):
        # Exclude the missing Mood row and feature-only track to obtain
        # complete, identical candidate sets across all seven methods.
        manifest = self.root / "complete.json"
        manifest.write_text(json.dumps([self.keys[i] for i in (0, 1, 3)]),
                            encoding="utf-8")
        args = self.args(eligible_manifest=manifest, seeds=3, top_k=1)
        baseline = bm.benchmark(args)
        args.full_ranking_fusion = True
        args.hybrid_budgets = [1, 2, 3]
        full = bm.benchmark(args)
        self.assertEqual(full["comparisons"], baseline["comparisons"])
        result = full["full_ranking_fusion"]
        self.assertEqual(result["candidate_count_per_seed"], 2)
        self.assertEqual(len(result["correlations"]), 21)
        self.assertEqual(len(result["fusions"]), 4)
        hybrid = full["hybrid_candidate_budgets"]
        self.assertEqual([x["matched_queries"] for x in hybrid["budgets"]], [3, 3, 0])
        self.assertEqual(len(hybrid["budgets"][0]["strategies"]), 5)
        self.assertNotIn("private/", json.dumps(hybrid))
        self.assertTrue(all(x["available_queries"] == 3 for x in result["fusions"]))
        self.assertNotIn("private/", json.dumps(result))
        self.assertNotIn("private-model", json.dumps(result))

    def test_native_full_ranking_missing_inputs_not_imputed(self):
        manifest = self.root / "incomplete.json"
        manifest.write_text(json.dumps(self.keys), encoding="utf-8")
        result = bm.benchmark(self.args(eligible_manifest=manifest, seeds=5,
                                        full_ranking_fusion=True))["full_ranking_fusion"]
        self.assertTrue(all(x["available_queries"] == 0 for x in result["fusions"]))
        row = next(x for x in result["correlations"] if x["left"] == bm.G_CC and x["right"] == bm.M_CC)
        self.assertEqual(row["comparable_queries"], 0)
        self.assertIsNone(row["spearman"])

    def test_pool_recall_direction_and_missing_depth(self):
        self.assertEqual(bm.pool_recall([1, 2, 3, 4], [3, 4], 2, 2, 5), 0)
        self.assertEqual(bm.pool_recall([1, 2, 3, 4], [3, 4], 2, 3, 5), 1)
        self.assertEqual(bm.pool_recall([1, 2, 3, 4], [3, 4], 2, 4, 5), 2)
        self.assertIsNone(bm.pool_recall([1, 2], [3, 4], 2, 3, 5))
        self.assertIsNone(bm.pool_recall([1, 2, 3], [3], 2, 3, 5))
        self.assertIsNone(bm.pool_recall([1, 2, 3], [3, 4], 2, 4, 3))

    def test_original_cohort_hash_and_exact_ignore_filter(self):
        import hashlib
        tracks = self.root / "original.txt"
        plan = self.root / "plan.json"
        keys = ["private/ignored.flac"] + [f"private/track-{i}-ä.flac" for i in range(239)]
        raw = ("\n".join(keys) + "\n").encode("utf-8")
        tracks.write_bytes(raw)
        plan.write_text(json.dumps({"manifest_sha256": hashlib.sha256(raw).hexdigest()}),
                        encoding="utf-8")
        admitted, counts = bm.frozen_cohort(tracks, plan, {"private/ignored.flac"})
        self.assertEqual(admitted, sorted(keys[1:]))
        self.assertEqual(counts["excluded_bliss_ignore"], 1)
        self.assertTrue(counts["original_sha256_verified"])
        self.assertEqual(tracks.read_bytes(), raw)
        tracks.write_bytes(raw + b"x")
        with self.assertRaisesRegex(ValueError, "original_manifest_hash_mismatch"):
            bm.frozen_cohort(tracks, plan, set())

    def test_overlap_fixed_denominator(self):
        self.assertIsNone(bm.overlap([0], [0, 1], 2))
        self.assertEqual(bm.overlap([0, 1], [1, 2], 2),
                         {"overlap": 1, "left_only": 1, "right_only": 1})
        self.assertEqual(bm.overlap([0, 1], [2, 3], 2)["overlap"], 0)

    def test_manifest_duplicates_ignored_and_snapshot_journal_refused(self):
        eligible, ignored, _, _ = bm.load_bliss(self.bliss, (1.0,) * 23)
        manifest = self.root / "eligible.json"
        for keys in ([self.keys[0], self.keys[0]],
                     [self.keys[0], "private/ignored.flac"]):
            manifest.write_text(json.dumps(keys), encoding="utf-8")
            with self.assertRaises(ValueError):
                bm.eligible_keys(manifest, eligible, ignored)
        Path(str(self.bliss) + "-wal").touch()
        with self.assertRaises(ValueError):
            bm.frozen_path(self.bliss)

    def test_model_selection_must_be_unambiguous_and_opt_in(self):
        with closing(sqlite3.connect(self.features)) as con, con:
            con.execute("UPDATE feature_models SET validated_against_essentia=0")
        with self.assertRaises(ValueError):
            bm.resolve_models(self.features, {}, False)
        result = bm.resolve_models(self.features, {}, True)
        self.assertFalse(result["genre"][1])
        with closing(sqlite3.connect(self.features)) as con, con:
            con.execute("INSERT INTO feature_models VALUES ('another','prep','mean','[]',1)")
            con.execute("UPDATE feature_tracks SET model_key='another' WHERE track_file=? AND model_id='genre'",
                        (self.keys[0],))
        with self.assertRaises(ValueError):
            bm.resolve_models(self.features, {}, True)
        self.assertEqual(bm.resolve_models(self.features, {"genre": "another"}, True)["genre"],
                         ("another", True))

    def test_duplicate_bliss_exact_key_fails(self):
        with closing(sqlite3.connect(self.bliss)) as con, con:
            con.execute("INSERT INTO TracksV2 SELECT * FROM TracksV2 WHERE File=?", (self.keys[0],))
        with self.assertRaises(ValueError):
            bm.load_bliss(self.bliss, (1.0,) * 23)

    def test_native_benchmark_independent_manifest(self):
        self.assertTrue(self.binary.is_file(), "Build native retrieval binary before tests")
        manifest = self.root / "eligible.json"
        manifest.write_text(json.dumps(self.keys), encoding="utf-8")
        before = (bm.file_digest(self.bliss), bm.file_digest(self.features))
        report = bm.benchmark(self.args(eligible_manifest=manifest, seeds=5, bliss_pool_sizes=[2, 3, 4, 5]))
        self.assertEqual(report["universe"]["keys"], 5)
        self.assertEqual(report["universe"]["eligible_keys_absent_from_nonignored_bliss_catalog"], 1)
        self.assertEqual(report["methods"][bm.BLISS]["anchor_unavailable_queries"], 1)
        self.assertEqual(report["methods"]["genre:affine_cosine_v1"]["anchor_unavailable_queries"], 0)
        self.assertEqual(report["methods"]["moodtheme:affine_cosine_v1"]["anchor_unavailable_queries"], 1)
        self.assertEqual(len(report["methods"]), 7)
        self.assertEqual(len(report["comparisons"]), 21)
        recall = report["candidate_pool_recall"]
        self.assertEqual(len(recall), 24)
        self.assertTrue(all(r["comparable_queries"] == 0 for r in recall if r["bliss_pool_size"] == 5))
        row = next(r for r in recall if r["method"] == "genre:affine_cosine_v1" and r["bliss_pool_size"] == 2)
        overlap = next(r for r in report["comparisons"] if r["left"] == bm.BLISS and r["right"] == row["method"])
        self.assertEqual(row["recovered_count"], overlap["overlap_count"])
        self.assertTrue(report["source_database_hashes_unchanged"])
        self.assertEqual(before, (bm.file_digest(self.bliss), bm.file_digest(self.features)))
        self.assertNotIn("private/", json.dumps(report))
        self.assertNotIn("private-model", json.dumps(report))
        self.assertNotIn(str(self.root), json.dumps(report))
        self.assertFalse(report["timing"]["production_speed_comparison_valid"])
        self.assertIsNone(report["timing"]["per_engine_peak_memory_bytes"])
        self.assertEqual(list(self.root.glob("essentia-engine-benchmark-*")), [])

    def test_cli_diagnostics_redact_paths_and_identify_failing_stage(self):
        cmd = [sys.executable, str(SCRIPT), "--bliss-db", str(self.bliss),
               "--feature-db", str(self.features), "--retrieval-binary", str(self.binary),
               "--output", str(self.root / "aggregate.json"), "--seeds", "1", "--top-k", "2"]
        journal = Path(str(self.bliss) + "-wal")
        journal.touch()
        run = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 2)
        self.assertIn("bliss_snapshot: sqlite_companion_present_wal", run.stderr)
        self.assertNotIn(str(self.root), run.stderr)
        journal.unlink()
        with closing(sqlite3.connect(self.bliss)) as con, con:
            con.execute("INSERT INTO TracksV2 SELECT * FROM TracksV2 WHERE File=?", (self.keys[0],))
        run = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 2)
        self.assertIn("bliss_catalog: bliss_duplicate_exact_key", run.stderr)
        self.assertNotIn("private/", run.stderr)
        self.assertFalse((self.root / "aggregate.json").exists())

    def test_cli_default_proxy_and_existing_report(self):
        cmd = [sys.executable, str(SCRIPT), "--bliss-db", str(self.bliss),
               "--feature-db", str(self.features), "--retrieval-binary", str(self.binary),
               "--output", str(self.root / "aggregate.json"), "--seeds", "1", "--top-k", "2"]
        run = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        report = json.loads(run.stdout)
        self.assertEqual(report["universe"]["mode"], "all_nonignored_bliss_catalog_keys_proxy")
        self.assertEqual(report["universe"]["keys"], 4)
        saved = (self.root / "aggregate.json").read_bytes()
        again = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        self.assertEqual(again.returncode, 2)
        self.assertNotIn(str(self.root), again.stderr)
        self.assertEqual(saved, (self.root / "aggregate.json").read_bytes())


if __name__ == "__main__":
    unittest.main()
