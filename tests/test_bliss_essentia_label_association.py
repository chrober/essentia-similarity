"""Independent synthetic fixture: exact identity, coverage, correlation."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys
import tempfile
import unittest
from contextlib import closing

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import bliss_essentia_label_association as study


class AssociationTest(unittest.TestCase):
    def test_exact_key_matched_coverage_and_geometry(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); bliss=root/"bliss.db"; feature=root/"features.db"
            with closing(sqlite3.connect(bliss)) as b:
                b.execute("CREATE TABLE TracksV2(File TEXT PRIMARY KEY,Ignore INTEGER,"+
                    ",".join('"'+x+'" REAL' for x in study.BLISS_COLUMNS)+")")
                for i,key in enumerate(("A","B","C","D","E","F","G","a","I")):
                    values=[i/8,1-i/8,0.5]+[0.0]*20
                    if key=="G":
                        values[0]=None
                    b.execute("INSERT INTO TracksV2 VALUES("+",".join("?" for _ in range(25))+")",
                              (key,int(key=="I"),*values))
                b.commit()
            with closing(sqlite3.connect(feature)) as s:
                s.executescript("""PRAGMA user_version=3;
                    CREATE TABLE feature_models(model_key TEXT PRIMARY KEY,preprocessing_version TEXT,
                        aggregation TEXT,classes_json TEXT,validated_against_essentia INTEGER);
                    CREATE TABLE feature_tracks(track_file TEXT,model_id TEXT,capability TEXT,
                        model_key TEXT,audio_sha256 TEXT,scores_f32_le BLOB,PRIMARY KEY(track_file,model_id));
                    CREATE TABLE feature_track_state(track_file TEXT,model_id TEXT,
                        model_key TEXT,file_size INTEGER,PRIMARY KEY(track_file,model_id));""")
                for name,cap,n in study.HEADS:
                    s.execute("INSERT INTO feature_models VALUES(?,?,?,?,0)",
                        (name+"-pin","pre","mean",json.dumps(["label"+str(i) for i in range(n)])))
                    for i,key in enumerate(("A","B","C","D","E","F","G","a","I")):
                        if key=="a" or (key=="D" and name=="moodtheme"):
                            continue
                        x=i/8
                        sha="b"*64 if key=="E" and name=="moodtheme" else "a"*64
                        blob=struct.pack("<"+"f"*n,x,1-x,0.25,*([0.0]*(n-3)))
                        s.execute("INSERT INTO feature_tracks VALUES(?,?,?,?,?,?)",
                                  (key,name,cap,name+"-pin",sha,blob))
                        state="wrong" if key=="F" and name=="genre" else name+"-pin"
                        s.execute("INSERT INTO feature_track_state VALUES(?,?,?,10)",(key,name,state))
                s.commit()
            pins={"genre":"genre-pin","moodtheme":"moodtheme-pin"}
            hashes=[hashlib.sha256(p.read_bytes()).hexdigest() for p in (bliss,feature)]
            with self.assertRaises(ValueError):
                study.association(bliss,feature,pins)
            report=study.association(bliss,feature,pins,True)
            self.assertEqual(report["matched_track_count"],3)
            self.assertEqual(report["bliss_catalog"],{"nonignored":8,"ignored":1,"invalid_vector":1})
            self.assertEqual(report["matched_coverage"],{"dual_head_available":4,
                "one_head_available":2,"dual_head_state_conflict":1,"no_head_available":1,
                "matched_bliss_and_both_heads":3})
            for name,_,n in study.HEADS:
                m=report["pearson_rows_bliss_columns_essentia_labels"][name]
                self.assertEqual((len(m),len(m[0])),(23,n))
                self.assertAlmostEqual(m[0][0],1.0)
                self.assertAlmostEqual(m[0][1],-1.0)
                self.assertAlmostEqual(m[1][0],-1.0)
                self.assertIsNone(m[2][0])
                self.assertIsNone(m[0][2])
            self.assertEqual(hashes,[hashlib.sha256(p.read_bytes()).hexdigest() for p in (bliss,feature)])
            self.assertFalse(report["model_fitted"])
            self.assertFalse(report["audio_identity_verified"])
            self.assertFalse(report["statistical_inference_performed"])
            # Exact same closed snapshot / prior report replay.
            try:
                import bliss_essentia_covariance_cca as cca
            except ModuleNotFoundError as e:
                if e.name!="numpy":
                    raise
            else:
                prior=root/"prior.json"
                prior.write_text(json.dumps(report),encoding="utf-8")
                result=cca.run(bliss,feature,pins,True,prior)
                self.assertEqual(result["matched_track_count"],3)
                self.assertLessEqual(result["independent_matrix_max_abs_error"],1e-10)
                self.assertFalse(result["cca_holdout_evaluated"])
                self.assertTrue(result["source_bytes_unchanged"])
                self.assertEqual(result["internal"]["bliss"]["constant_labels"],
                                 list(study.BLISS_COLUMNS[2:]))
                report["matched_track_count"]+=1
                prior.write_text(json.dumps(report),encoding="utf-8")
                with self.assertRaises(ValueError):
                    cca.run(bliss,feature,pins,True,prior)
            # Strict companion guard, then incompatible source model pin.
            wal=Path(str(feature)+"-wal"); wal.touch()
            with self.assertRaises(ValueError):
                study.association(bliss,feature,pins,True)
            wal.unlink()
            with self.assertRaises(ValueError):
                study.association(bliss,feature,{"genre":"wrong","moodtheme":"moodtheme-pin"},True)


if __name__=="__main__":
    unittest.main()
