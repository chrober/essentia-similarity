import sqlite3
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from audit_full_library_identity import component_sizes, describe, identity_rows, UNKNOWN

class AuditTests(unittest.TestCase):
    def test_transitive_and_unknown(self):
        rows = [[("artist","a"),("album",1),UNKNOWN],
                [("artist","a"),("album",2),("recording","r")],
                [("artist","b"),("album",2),("recording","s")],
                [("artist","c"),("album",3),UNKNOWN]]
        self.assertEqual(component_sizes(rows,True),[4])
        self.assertEqual(component_sizes(rows,False),[3,1])
        self.assertEqual(describe([])["largest_component_fraction"],None)

    def test_verified_exact_join_and_missing(self):
        s,l = sqlite3.connect(":memory:"),sqlite3.connect(":memory:")
        try:
            s.executescript("""
            CREATE TABLE metadata(key,value);
            INSERT INTO metadata VALUES ('schema_identity','lyrion-track-identities-v1'),('lms_scan_time','1');
            CREATE TABLE track_identity(database_file,lms_track_id,lms_urlmd5,recording_mbid);
            CREATE TABLE track_artist_identity(database_file,role,canonical_key);
            INSERT INTO track_identity VALUES ('a',1,'hash',NULL),('b',2,'stale',NULL);
            INSERT INTO track_artist_identity VALUES ('a','ARTIST','one'),('a','TRACKARTIST','two');
            """)
            s.execute("INSERT INTO metadata VALUES (?,?)",("media_roots_identity","a"*64))
            l.executescript("""
            CREATE TABLE tracks(id,urlmd5,musicbrainz_id,album,remote,audio);
            CREATE TABLE albums(id);
            INSERT INTO albums VALUES (10);
            INSERT INTO tracks VALUES (1,'hash',NULL,10,0,1),(2,'current',NULL,10,0,1);
            """)
            verified = []
            rows, counts = identity_rows(["a","b","A"],s,l,verified)
            self.assertEqual(verified,[("a",1,rows[0])])
            self.assertEqual(len(rows),1)
            self.assertIn(("artist","two"),rows[0])
            self.assertEqual(counts["lms_identity_mismatch"],1)
            self.assertEqual(counts["missing_or_ambiguous_snapshot_key"],1)
            self.assertEqual(counts["recording_mbid_unavailable"],1)
        finally:
            s.close()
            l.close()
