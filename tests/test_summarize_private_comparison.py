import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "summarize_private_comparison.py"
spec = importlib.util.spec_from_file_location("summarizer", SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def fixture(scores=(0.9, 0.6, 0.2, 0.1)):
    n = len(scores)
    complete = all(x is not None for x in scores)
    order = sorted(range(n), key=lambda i: (-scores[i], i)) if complete else []
    positions = {i: rank for rank, i in enumerate(order)}
    metrics = [
        {"metric": name, "complete_pool": complete,
         "scored_count": sum(s is not None for s in scores),
         "candidates": [
             {"baseline_rank": i, "score": s, "shadow_rank": positions.get(i),
              "unavailable_reason": None if s is not None else "private-reason"}
             for i, s in enumerate(scores)]}
        for name in m.METRICS
    ]
    return {"schema": m.SCHEMA, "candidate_count": n,
            "production_metric_selected": False, "playlist_or_queue_mutated": False,
            "experimental_preview_opt_in": True,
            "heads": [
                {"model_id": h, "expected_model_key": "private-model-key",
                 "anchor_status": "experimental", "metrics": copy.deepcopy(metrics)}
                for h in m.HEADS]}


class SummaryTests(unittest.TestCase):
    def test_complete_order_and_pairwise_count(self):
        r = m.summarize(fixture())
        self.assertEqual(len(r["metrics"]), 16)
        self.assertEqual(len(r["pairwise"]), 120)
        self.assertEqual(r["metrics"][0]["spearman_vs_bliss"], 1)
        self.assertEqual(r["pairwise"][0]["spearman"], 1)
        self.assertEqual(r["metrics"][0]["top_k_vs_bliss"][0]["overlap_count"], 3)
        self.assertAlmostEqual(r["metrics"][0]["distribution"]["median"], .4)
        self.assertNotIn("private-model-key", json.dumps(r))

    def test_reversed_tied_and_constant(self):
        self.assertEqual(m.summarize(fixture((.1, .2, .6, .9)))
                         ["metrics"][0]["spearman_vs_bliss"], -1)
        tied = m.summarize(fixture((.8, .8, .8, .8)))["metrics"][0]
        self.assertIsNone(tied["spearman_vs_bliss"])
        self.assertTrue(tied["top_k_vs_bliss"][0]["boundary_tie"])
        self.assertEqual(tied["distribution"]["distinct_scores"], 1)
        self.assertAlmostEqual(m.spearman([1, 1, 2], [1, 2, 3]), .8660254037844386)

    def test_missing_preserves_coverage_without_partial_rank(self):
        r = m.summarize(fixture((.9, None, .3, .2)))
        self.assertEqual(r["metrics"][0]["coverage"], .75)
        self.assertIsNone(r["metrics"][0]["spearman_vs_bliss"])
        self.assertIsNone(r["metrics"][0]["top_k_vs_bliss"])
        self.assertEqual(r["pairwise"][0]["common_scored_count"], 3)
        self.assertIsNone(r["pairwise"][0]["spearman"])
        self.assertNotIn("private-reason", json.dumps(r))

    def test_cross_head_disagreement(self):
        doc = fixture()
        doc["heads"][1]["metrics"] = fixture((.1, .2, .6, .9))["heads"][1]["metrics"]
        r = m.summarize(doc)
        pair = next(p for p in r["pairwise"] if p["left"]["head"] != p["right"]["head"])
        self.assertEqual(pair["spearman"], -1)
        self.assertEqual(pair["top_k_overlap"][0]["overlap_count"], 2)

    def test_rejects_malformed_and_forged_rank(self):
        mutations = [
            ("score", float("nan")), ("score", -0.5), ("score", True),
            ("baseline_rank", 1), ("shadow_rank", 1), ("unavailable_reason", "x"),
        ]
        for key, value in mutations:
            doc = fixture()
            doc["heads"][0]["metrics"][0]["candidates"][0][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                m.summarize(doc)
        doc = fixture()
        doc["heads"][0]["metrics"][0]["complete_pool"] = False
        with self.assertRaises(ValueError):
            m.summarize(doc)

    def test_cli_and_bounded_input(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "private-report.json"
            path.write_text(json.dumps(fixture()), encoding="utf-8")
            cmd = [sys.executable, str(SCRIPT), "--report", str(path)]
            ok = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertEqual(json.loads(ok.stdout)["candidate_count"], 4)
            self.assertNotIn("private-model-key", ok.stdout)
            path.write_bytes(b" " * (m.LIMIT + 1))
            bad = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(bad.returncode, 2)
            self.assertEqual(bad.stdout, "")
            self.assertNotIn(str(path), bad.stderr)


if __name__ == "__main__":
    unittest.main()
