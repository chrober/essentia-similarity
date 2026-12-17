import json
from pathlib import Path
import sqlite3
import struct
import sys
import tempfile
import unittest
from contextlib import closing
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import evaluate_external_human_quality as h

class HQTests(unittest.TestCase):
    def test_frozen_panel(self):
        p=h.frozen()
        self.assertEqual(p["multipliers"].shape,(23,))
        self.assertAlmostEqual(p["multipliers"][0],.8530659367591733)
        self.assertEqual(p["scales"],[.7241471027173058,.2784679053459163])

    def test_cost_and_missingness(self):
        p={"multipliers":np.ones(23)*2,"scales":[2.,4.]}
        x=(np.zeros(23),np.zeros(143))
        y=(np.ones(23),np.ones(143))
        c=h.costs(x,y,p)
        self.assertAlmostEqual(c["U"],11.5)
        self.assertAlmostEqual(c["T"],92.)
        self.assertAlmostEqual(c["E"],35.75)
        self.assertAlmostEqual(c["H25"],.975*11.5+.025*35.75)
        self.assertAlmostEqual(c["H50"],.95*11.5+.05*35.75)
        self.assertIsNone(h.costs(x,(y[0],None),p)["H25"])
        self.assertIsNone(h.costs(x,(None,y[1]),p)["U"])

    def test_triplet_roles_ambiguity_and_coverage(self):
        p={"multipliers":np.ones(23),"scales":[1.,1.]}
        rows=[(np.full(23,x),np.full(143,x)) for x in (0.,.1,.8)]
        rows.append((np.full(23,.2),None))
        m={"source":"mtt","comparisons":[{"a":0,"b":1,"c":2,"preferred_edge":"ab"},
           {"a":0,"b":1,"c":3,"preferred_edge":"ab"},{"a":0,"b":2,"c":3,"preferred_edge":None}]}
        r=h.evaluate(m,rows,p)
        self.assertEqual(r["requested_triplets"],3)
        self.assertEqual(r["matched_decisive_triplets"],1)
        self.assertEqual(r["methods"]["U"]["available_decisive"],2)
        self.assertEqual(r["methods"]["E"]["available_decisive"],1)
        self.assertEqual(r["methods"]["U"]["accuracy_matched"],1.)
        self.assertFalse(h.correct("ab",[1.,1.,2.]))
        self.assertTrue(h.correct("ac",[1.,0.,2.]))

    def test_pair_objectives_and_ties(self):
        p={"multipliers":np.ones(23),"scales":[1.,1.]}
        rows=[(np.full(23,x),np.full(143,x)) for x in (0.,.1,.8)]
        m={"source":"ccmsim","comparisons":[{"a":0,"b":i,"ratings":{
            "overall_similarity":v,"cultural_similarity":1.,"recommendation_level":None}}
            for i,v in ((1,1.),(2,0.))]}
        d=h.evaluate(m,rows,p)["dimensions"]
        self.assertAlmostEqual(d["overall_similarity"]["methods"]["U"]["spearman_matched"],1.)
        self.assertIsNone(d["cultural_similarity"]["methods"]["U"]["spearman_matched"])
        self.assertEqual(d["recommendation_level"]["labeled_pairs"],0)
        np.testing.assert_array_equal(h.midranks([3.,1.,1.]),[2.,.5,.5])

    def test_end_to_end_private_synthetic_databases(self):
        panel=h.frozen()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); bp=root/"bliss.db"; ep=root/"essentia.db"; mp=root/"manifest.json"
            keys=["PRIVATE_A","PRIVATE_B","PRIVATE_C","PRIVATE_D"]
            hashes=["a"*64,"b"*64,"c"*64,"d"*64]
            with closing(sqlite3.connect(bp)) as b:
                b.execute("CREATE TABLE TracksV2(File TEXT PRIMARY KEY,Ignore INTEGER,"+
                    ",".join('"'+x+'" REAL' for x in h.BLISS_COLUMNS)+")")
                for i,key in enumerate(keys):
                    b.execute("INSERT INTO TracksV2 VALUES("+",".join("?" for _ in range(25))+")",(key,0,*([i/5]*23)))
                b.commit()
            with closing(sqlite3.connect(ep)) as e:
                e.executescript("""PRAGMA user_version=3;
                    CREATE TABLE feature_models(model_key TEXT PRIMARY KEY,preprocessing_version TEXT,
                        aggregation TEXT,classes_json TEXT,validated_against_essentia INTEGER);
                    CREATE TABLE feature_tracks(track_file TEXT,model_id TEXT,capability TEXT,
                        model_key TEXT,audio_sha256 TEXT,scores_f32_le BLOB,PRIMARY KEY(track_file,model_id));
                    CREATE TABLE feature_track_state(track_file TEXT,model_id TEXT,
                        model_key TEXT,file_size INTEGER,PRIMARY KEY(track_file,model_id));""")
                for name,cap,n in h.HEADS:
                    p=panel["models"][name]
                    e.execute("INSERT INTO feature_models VALUES(?,?,?,?,?)",(p["model_key"],p["preprocessing_version"],
                        p["aggregation"],json.dumps(p["labels"]),int(p["validated_against_essentia"])))
                    for i,key in enumerate(keys):
                        if i==3 and name=="moodtheme":
                            continue
                        raw=struct.pack("<"+"f"*n,i/5,1-i/5,.25,*([0.]*(n-3)))
                        e.execute("INSERT INTO feature_tracks VALUES(?,?,?,?,?,?)",(key,name,cap,p["model_key"],hashes[i],raw))
                        e.execute("INSERT INTO feature_track_state VALUES(?,?,?,10)",(key,name,p["model_key"]))
                e.commit()
            m={"schema":"hq01-external-clip-manifest-v1","source":"mtt","label_scope":"retrospective_external",
               "rights_and_clip_provenance_attested":True,"bliss_extractor_compatibility_attested":True,
               "snapshots":{"bliss":h.file_digest(bp).hex(),"essentia":h.file_digest(ep).hex()},
               "tracks":[{"clip_id":"PRIVATE_CLIP_"+str(i),"key":key,"audio_sha256":sha,"bliss_audio_sha256":sha}
                         for i,(key,sha) in enumerate(zip(keys,hashes))],
               "comparisons":[{"a":0,"b":1,"c":2,"preferred_edge":"ab"},
                              {"a":0,"b":1,"c":3,"preferred_edge":"ab"}]}
            def run():
                mp.write_text(json.dumps(m),encoding="utf-8")
                return h.run(bp,ep,mp,h.file_digest(mp).hex())
            r=run()
            self.assertEqual(r["both_available_clips"],3)
            self.assertEqual(r["evaluation"]["matched_decisive_triplets"],1)
            self.assertNotIn("PRIVATE",json.dumps(r))
            self.assertTrue(r["source_bytes_unchanged"])
            m["tracks"][1]["audio_sha256"]="e"*64
            m["tracks"][1]["bliss_audio_sha256"]="e"*64
            r=run()
            self.assertEqual(r["both_available_clips"],2)
            self.assertEqual(r["evaluation"]["matched_decisive_triplets"],0)
            m["comparisons"].append(dict(m["comparisons"][0]))
            with self.assertRaises(ValueError):
                run()
            m["comparisons"].pop()
            m["snapshots"]["bliss"]="0"*64
            with self.assertRaises(ValueError):
                run()

if __name__=="__main__":
    unittest.main()
