"""Fictional native-component learning contract and holdout isolation."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import struct
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import learn_two_head_triplets as learner
from test_analyser_schema import ddl


def fixture():
    # Four partitions, three distinct fictional triplets each.
    tracks=[]; groups=[]; comparisons=[]; votes=[]; rows=[]
    heads={m:{"model_key":m+"-pin","labels":[f"L{i}" for i in range(n)],
              "preprocessing_version":"pre","aggregation":"mean",
              "metrics":[learner.METRIC]} for m,n in (("genre",87),("moodtheme",56))}
    for part in learner.PARTS:
        for j in range(3):
            i=len(comparisons); a=len(tracks)
            tracks.extend(f"fictional-{i}-{k}" for k in range(3))
            groups.extend({"track_index":a+k,"artist_group":f"artist-{i}",
                           "album_group":f"album-{i}","recording_group":f"recording-{a+k}"}
                          for k in range(3))
            cmp={"kind":"triplet","a":a,"b":a+1,"c":a+2}
            comparisons.append(cmp)
            votes.append({"ordinal":i,"a":a,"b":a+1,"c":a+2,"partition":part,
                          "preferred_edge":"ab" if part in ("train","validation") else None})
            edges=[]
            for role,values in zip(learner.ROLES,((0.,1.),(1.,0.),(1.,1.))):
                components={}
                for key,val in zip(learner.COMPONENTS,values):
                    components[key]={"cost":val,"left_issue":None,"right_issue":None,"metric_issue":None}
                edges.append({"role":role,"components":components})
            rows.append({"ordinal":i,"kind":"triplet","edges":edges})
    manifest={"schema":learner.SCHEMA,"scope":"fictional_only",
              "protocol":"fixed-two-head-logistic-v1","track_groups":groups,"comparisons":votes}
    request={"schema":"essentia-component-evaluation-v1","private_evaluation_opt_in":True,
             "closed_snapshot_opt_in":True,"experimental_preview_opt_in":True,
             "feature_database":"fixture-only","generation_sha256":"a"*64,
             "source_provenance":"fictional","heads":heads,"tracks":tracks,"comparisons":comparisons,
             "evaluation_manifest_sha256":""}
    report={"schema":"essentia-private-components-v1","request_sha256":"",
            "evaluation_manifest_bytes_verified":False,"rows":rows}
    return request,manifest,report


def write(root,req,manifest,report):
    m=root/"manifest.json"; q=root/"request.json"; r=root/"report.json"
    m.write_text(json.dumps(manifest),encoding="utf-8")
    req["evaluation_manifest_sha256"]=hashlib.sha256(m.read_bytes()).hexdigest()
    q.write_text(json.dumps(req),encoding="utf-8")
    report.update({k:req[k] for k in ("generation_sha256","source_provenance",
        "evaluation_manifest_sha256","experimental_preview_opt_in","heads")})
    report["request_sha256"]=hashlib.sha256(q.read_bytes()).hexdigest()
    r.write_text(json.dumps(report),encoding="utf-8")
    return q,m,r


class LearningTest(unittest.TestCase):
    def test_fixed_fit_and_matched_coverage(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); req,m,r=fixture()
            missing=r["rows"][6]["edges"][0]["components"][learner.COMPONENTS[1]]
            missing.update(cost=None,right_issue="feature_row_missing")
            args=write(root,req,m,r)
            out=learner.run(*args)
            self.assertGreater(out["fitted_genre_weight"],0.5)
            self.assertLessEqual(out["fitted_genre_weight"],1)
            self.assertLess(out["training_objective"],out["equal_weight_training_objective"])
            val=out["metrics"]["validation"]
            self.assertEqual(val["dual_head_complete"],2)
            self.assertEqual(val["genre_complete"],3)
            self.assertEqual(val["moodtheme_complete"],2)
            for x in val["matched_comparators"].values():
                self.assertEqual(x["scorable"],2)
                self.assertEqual(x["requested"],3)
            self.assertEqual(val["matched_comparators"]["fitted"]["correct"],2)
            self.assertEqual(val["matched_comparators"]["equal_weight"]["ties_as_incorrect"],2)
            self.assertFalse(out["sealed_test_evaluated"])
            self.assertFalse(out["calibration_performed"])
            # Changing validation votes or reserved costs cannot affect fit.
            m["comparisons"][7]["preferred_edge"]="ac"
            r["rows"][9]["edges"][0]["components"][learner.COMPONENTS[0]]["cost"]=0.7
            other=learner.run(*write(root,req,m,r))
            self.assertEqual(other["fitted_genre_weight"],out["fitted_genre_weight"])
            self.assertNotEqual(other["metrics"]["validation"],val)
            self.assertFalse(other["production_metric_selected"])

    def test_boundaries_and_refusals(self):
        rows=[("ab",{"ab":(0.,0.),"ac":(0.,0.),"bc":(0.,0.)})]
        self.assertAlmostEqual(learner.fit(rows)[0],0.5)
        self.assertEqual(learner.score(rows,.5,1)["ties_as_incorrect"],1)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for kind in ("group","track","ordinal","reserved-label","wrong-head","invalid-cost","no-train"):
                q,m,r=fixture()
                if kind=="group":
                    m["track_groups"][18]["artist_group"]=m["track_groups"][0]["artist_group"]
                elif kind=="track":
                    q["comparisons"][6]["a"]=0
                    m["comparisons"][6]["a"]=0
                elif kind=="ordinal":
                    r["rows"][0]["ordinal"]=1
                elif kind=="reserved-label":
                    m["comparisons"][9]["preferred_edge"]="ab"
                elif kind=="wrong-head":
                    q["heads"]["genre"]["metrics"]=["weighted_jaccard_v1"]
                elif kind=="invalid-cost":
                    r["rows"][0]["edges"][0]["components"][learner.COMPONENTS[0]]["cost"]=1.1
                else:
                    missing_part = "train" if kind == "no-train" else "validation"
                    for row, vote in zip(r["rows"], m["comparisons"]):
                        if vote["partition"] != missing_part:
                            continue
                        row["edges"][0]["components"][learner.COMPONENTS[0]].update(cost=None,left_issue="feature_row_missing")
                with self.subTest(kind=kind), self.assertRaises(ValueError):
                    learner.run(*write(root,q,m,r))
            q,m,r=fixture()
            args=write(root,q,m,r)
            args[1].write_bytes(args[1].read_bytes()+b"\n")
            with self.assertRaises(ValueError):
                learner.run(*args)
            args=write(root,q,m,r)
            args[0].write_bytes(args[0].read_bytes()+b"\n")
            with self.assertRaises(ValueError):
                learner.run(*args)

    @unittest.skipUnless(os.environ.get("ESSENTIA_COMPONENT_BIN"),"native extractor not configured")
    def test_real_native_extractor_to_fictional_learner(self):
        binary=Path(os.environ["ESSENTIA_COMPONENT_BIN"]).resolve(strict=True)
        analyser=Path(os.environ["ESSENTIA_ANALYSER_SOURCE"])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); q,m,r=fixture()
            dbpath=root/"features.sqlite"
            with closing(sqlite3.connect(dbpath)) as db:
                db.executescript(ddl(analyser,"storage.rs"))
                db.executescript(ddl(analyser,"scan_history.rs"))
                db.execute("PRAGMA user_version=3")
                for name,n in (("genre",87),("moodtheme",56)):
                    cap="genre" if name=="genre" else "mood_theme"
                    pin=q["heads"][name]["model_key"]
                    db.execute("INSERT INTO feature_models VALUES(?,?,?,?,?,?,?,0)",
                        (pin,"fixture","fixture","{}","pre","mean",json.dumps(q["heads"][name]["labels"])))
                    for i,key in enumerate(q["tracks"]):
                        # Artificial oracle: A and B have same genre; A and C
                        # same mood. Only a pipeline qualification, no music.
                        invert=i%3==(2 if name=="genre" else 1)
                        values=[j/(n-1) for j in range(n)]
                        if invert:
                            values=[1-v for v in values]
                        db.execute("""INSERT INTO feature_tracks(track_file,model_id,capability,audio_sha256,
                            model_key,scores_f32_le,patches_analyzed) VALUES(?,?,?,?,?,?,1)""",
                            (key,name,cap,"a"*64,pin,struct.pack("<"+"f"*n,*values)))
                        db.execute("INSERT INTO feature_track_state VALUES(?,?,10,1,?)",(key,name,pin))
                db.commit()
            q["feature_database"]=str(dbpath)
            q["generation_sha256"]=hashlib.sha256(dbpath.read_bytes()).hexdigest()
            request,manifest,_=write(root,q,m,r)
            private=root/"native-private.json"; coverage=root/"native-coverage.json"
            proc=subprocess.run([str(binary),"--request",str(request),"--private-report",str(private),
                                 "--coverage-report",str(coverage)],capture_output=True,timeout=30)
            self.assertEqual(proc.returncode,0,proc.stderr)
            out=learner.run(request,manifest,private)
            self.assertGreater(out["fitted_genre_weight"],0.5)
            self.assertEqual(out["metrics"]["validation"]["matched_comparators"]["fitted"]["correct"],3)
            self.assertEqual(hashlib.sha256(dbpath.read_bytes()).hexdigest(),q["generation_sha256"])


if __name__=="__main__":
    unittest.main()
