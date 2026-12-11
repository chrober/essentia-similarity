import csv
import json
from pathlib import Path
import sqlite3
from contextlib import closing
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import replay_local_human_pilot as p
import benchmark_independent_engines as bm


class PilotReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ratings = self.root / "ratings.csv"
        self.audit = self.root / "audit.json"
        self.bliss = self.root / "bliss.db"
        self.output = self.root / "report.json"
        self.pairs = []
        with self.ratings.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream, delimiter=";")
            writer.writerow(p.FIELDS)
            for i in range(12):
                a, b = f"private/{2*i}-ä", f"private/{2*i+1}-ä"
                writer.writerow([a, b, 1+i%5, 1+i%5, 1+i%5, 1+i%5, 3, "private note"])
                self.pairs.append({"pair_number": i+1, "left": a, "right": b,
                                   "similarity_scores_not_probabilities":
                                       {m: (i%5)/4 for m in p.SCORES}})
        self.save_audit()
        with closing(sqlite3.connect(self.bliss)) as con, con:
            columns = ", ".join(f'"{c}" REAL' for c in bm.BLISS_COLUMNS)
            con.execute(f"CREATE TABLE TracksV2(File TEXT, Ignore INTEGER, {columns})")
            for i, item in enumerate(self.pairs):
                for key, value in ((item["left"], 0.), (item["right"], float(5-i%5))):
                    con.execute("INSERT INTO TracksV2 VALUES ("+",".join("?" for _ in range(25))+")",
                                (key, int(i==0 and key==item["right"]), *([value]*23)))

    def save_audit(self):
        self.audit.write_text(json.dumps({
            "schema": "private_blinded_local_ab_pilot_selection_v1",
            "pairs_private_do_not_open_before_review": self.pairs}), encoding="utf-8")

    def test_replay_exact_match_and_private_output(self):
        old = [bm.file_digest(x) for x in (self.ratings, self.audit, self.bliss)]
        r = p.evaluate(self.ratings, self.audit, self.bliss, self.output)
        self.assertEqual(r["full_12"]["matched_all_methods_pairs"], 11)
        self.assertEqual(r["music_11"]["matched_all_methods_pairs"], 10)
        self.assertEqual(r["bliss_unavailable_pair_reasons"], {"ignored_key": 1})
        self.assertAlmostEqual(r["music_11"]["available_by_method"]["global_genre_mood_equal"]
                               [p.RATINGS[0]]["spearman"], 1.)
        self.assertEqual(r["music_11"]["available_by_method"][bm.BLISS][p.RATINGS[0]]
                         ["scored_pairs"], 10)
        self.assertNotIn("private/", self.output.read_text(encoding="utf-8"))
        self.assertNotIn("private note", self.output.read_text(encoding="utf-8"))
        self.assertEqual(old, [bm.file_digest(x) for x in (self.ratings, self.audit, self.bliss)])
        with self.assertRaisesRegex(ValueError, "unsafe_output"):
            p.evaluate(self.ratings, self.audit, self.bliss, self.output)

    def test_exact_identity_orientation_refusal(self):
        self.pairs[0]["left"], self.pairs[0]["right"] = self.pairs[0]["right"], self.pairs[0]["left"]
        self.save_audit()
        with self.assertRaisesRegex(ValueError, "identity_order_mismatch"):
            p.load_pilot(self.ratings, self.audit)

    def test_global_formula_and_strict_missing(self):
        rows = [{"pair": ("a", "b"), "scores": {m: 0. for m in p.SCORES}}]
        rows[0]["scores"][p.G] = -1.
        rows[0]["scores"][p.M] = 1.
        rows[0]["scores"][p.E] = .5
        p.add_fusions_and_bliss(rows, {}, set(), set())
        self.assertEqual(rows[0]["scores"]["global_genre_mood_equal"], .5)
        self.assertEqual(rows[0]["scores"]["global_mood_audio_equal"], .875)
        self.assertIsNone(rows[0]["scores"][bm.BLISS])
        self.assertIsNone(p.rho([1, 1, 1], [1, 2, 3]))


if __name__ == "__main__":
    unittest.main()
