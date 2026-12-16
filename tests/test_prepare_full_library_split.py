import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from prepare_full_library_split import components, allocate, check_edges

class SplitTests(unittest.TestCase):
    def test_transitive_known_audio_and_artist(self):
        rows = [("a",[("artist","one")]),("b",[("artist","one"),("stored_audio_sha256","x")]),
                ("c",[("stored_audio_sha256","x")]),("d",[("album",1)])]
        self.assertEqual(components(rows),[["a","b","c"],["d"]])
        self.assertEqual(components(rows),components(list(reversed(rows))))
        assignment,_,ready = allocate(components(rows))
        self.assertFalse(ready)
        check_edges(rows,assignment)
        assignment["b"] = ("test",1)
        with self.assertRaises(ValueError):
            check_edges(rows,assignment)

    def test_large_group_and_balanced_split(self):
        # One 40% component, 600 independent components.
        rows = [(str(i),[("artist","giant" if i<400 else str(i))]) for i in range(1000)]
        groups = components(rows)
        assignment,summary,ready = allocate(groups)
        self.assertTrue(ready)
        self.assertEqual([summary[p]["tracks"] for p in ("train","calibration","validation","test")],
                         [600,100,150,150])
        self.assertEqual(assignment["399"][0],"train")
        check_edges(rows,assignment)
        self.assertEqual(allocate(components(rows[::-1])),(assignment,summary,ready))

    def test_impossible_split(self):
        rows = [(str(i),[("recording","unknown")]) for i in range(100)]
        _,_,ready = allocate(components(rows))
        self.assertFalse(ready)

    def test_archive_sha256(self):
        import hashlib
        p = Path(__file__).resolve().parents[1]/"research/full-library-retrieval/data/flr-01.json"
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),
            "b648da85a7ef9cface5ca971b610080fc294febf74d74ef14b8573bdefb6c13f")
