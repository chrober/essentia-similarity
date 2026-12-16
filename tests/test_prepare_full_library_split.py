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

    def test_prepare_replays_and_binds_real_synthetic_databases(self):
        import json
        import sqlite3
        import struct
        import tempfile
        from contextlib import closing
        from bliss_essentia_label_association import association, HEADS, BLISS_COLUMNS
        from audit_full_library_identity import audit
        from prepare_full_library_split import prepare, encoded
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            b,f,s,l,a,p = [root/name for name in ("b.db","f.db","s.db","l.db","association.json","prior.json")]
            keys = ["track-%03d"%i for i in range(240)]
            with closing(sqlite3.connect(b)) as db:
                db.execute("CREATE TABLE TracksV2(File TEXT PRIMARY KEY,Ignore INTEGER," +
                           ",".join('"'+x+'" REAL' for x in BLISS_COLUMNS)+")")
                db.executemany("INSERT INTO TracksV2 VALUES("+",".join("?" for _ in range(25))+")",
                               [(key,0,*([i/240]*23)) for i,key in enumerate(keys)])
                db.commit()
            with closing(sqlite3.connect(f)) as db:
                db.executescript("""PRAGMA user_version=3;
                    CREATE TABLE feature_models(model_key TEXT PRIMARY KEY,preprocessing_version TEXT,
                        aggregation TEXT,classes_json TEXT,validated_against_essentia INTEGER);
                    CREATE TABLE feature_tracks(track_file TEXT,model_id TEXT,capability TEXT,
                        model_key TEXT,audio_sha256 TEXT,scores_f32_le BLOB,PRIMARY KEY(track_file,model_id));
                    CREATE TABLE feature_track_state(track_file TEXT,model_id TEXT,
                        model_key TEXT,file_size INTEGER,PRIMARY KEY(track_file,model_id));""")
                for name,cap,n in HEADS:
                    db.execute("INSERT INTO feature_models VALUES(?,?,?,?,0)",
                               (name+"-pin","pre","mean",json.dumps(["label"+str(i) for i in range(n)])))
                    for i,key in enumerate(keys):
                        # First two have different metadata but same stored audio.
                        sha = "%064x"%(0 if i==1 else i)
                        db.execute("INSERT INTO feature_tracks VALUES(?,?,?,?,?,?)",
                                   (key,name,cap,name+"-pin",sha,struct.pack("<"+"f"*n,*([i/240]*n))))
                        db.execute("INSERT INTO feature_track_state VALUES(?,?,?,10)",(key,name,name+"-pin"))
                db.commit()
            with closing(sqlite3.connect(s)) as db:
                db.executescript("""CREATE TABLE metadata(key,value);
                    CREATE TABLE track_identity(database_file,lms_track_id,lms_urlmd5,recording_mbid);
                    CREATE TABLE track_artist_identity(database_file,role,canonical_key);""")
                db.executemany("INSERT INTO metadata VALUES (?,?)",
                               [("schema_identity","lyrion-track-identities-v1"),("lms_scan_time","1"),("media_roots_identity","a"*64)])
                db.executemany("INSERT INTO track_identity VALUES (?,?,?,?)",
                               [(key,i,"url-"+str(i),"00000000-0000-4000-8000-%012x"%i) for i,key in enumerate(keys[:-1])])
                db.executemany("INSERT INTO track_artist_identity VALUES (?,'ARTIST',?)",
                               [(key,"artist-"+str(i)) for i,key in enumerate(keys[:-1])])
                db.commit()
            with closing(sqlite3.connect(l)) as db:
                db.executescript("CREATE TABLE tracks(id,urlmd5,musicbrainz_id,album,remote,audio); CREATE TABLE albums(id);")
                db.executemany("INSERT INTO tracks VALUES (?,?,?,?,0,1)",
                               [(i,"url-"+str(i),"00000000-0000-4000-8000-%012x"%i,i) for i in range(240)])
                db.executemany("INSERT INTO albums VALUES (?)",[(i,) for i in range(240)])
                db.commit()
            a.write_bytes(encoded(association(b,f,{"genre":"genre-pin","moodtheme":"moodtheme-pin"},True)))
            old = audit(b,f,s,l,a)
            p.write_bytes(encoded(old))
            report, manifest = prepare(b,f,s,l,a,p)
            self.assertEqual(report["status"],"SPLIT_READY")
            self.assertEqual(report["excluded_unverified_artist_album"],1)
            self.assertEqual(report["conservative_graph_with_lms_id_and_stored_audio_sha"]["largest_component_tracks"],2)
            self.assertEqual(len(manifest["tracks"]),239)
            by_key = {row["key"]:row for row in manifest["tracks"]}
            self.assertEqual(by_key[keys[0]]["group"],by_key[keys[1]]["group"])
            self.assertEqual(by_key[keys[0]]["partition"],"train")
            self.assertNotIn(keys[-1],by_key)
            self.assertEqual((report,manifest),prepare(b,f,s,l,a,p))
            old["matched_tracks"] += 1
            p.write_bytes(encoded(old))
            with self.assertRaises(ValueError):
                prepare(b,f,s,l,a,p)
