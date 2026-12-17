import json
import sys
import unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from evaluate_configured_static_sensitivity import (configured_weights,geometry,replay_shared,CONFIG,WINNER,
    ALPHAS,OBS_SHA,BLEND_SHA)
from benchmark_independent_engines import file_digest
from evaluate_full_library_baselines import evaluate,METHODS
from full_library_blend_geometry import mean_pair_squared_distance

class ConfiguredSensitivityTests(unittest.TestCase):
    def test_exact_observation_and_frozen_transform(self):
        root=ROOT/"research/full-library-retrieval/data"
        obs=root/"nq-02c-preferences.json"
        blend=root/"flr-06.json"
        self.assertEqual(file_digest(obs).hex(),OBS_SHA)
        self.assertEqual(file_digest(blend).hex(),BLEND_SHA)
        o=json.loads(obs.read_bytes())
        b=json.loads(blend.read_bytes())
        w=configured_weights(o)
        self.assertAlmostEqual(w[0],5.208333333333333)
        self.assertAlmostEqual((w[0]/w[8])**2,225.)
        o["preferences"]["weight_tempo"]=0
        with self.assertRaises(ValueError):
            configured_weights(o)
        sd=np.asarray(b["training_std"])
        t=np.asarray(b["blend_models"][WINNER]["standardized_transform"])
        cal=np.random.default_rng(42).normal(size=(41,23))*sd
        f,s,c=geometry(cal,sd,w,t)
        self.assertEqual(len(f),5)
        np.testing.assert_array_equal(f[WINNER],t)
        d=cal[0]-cal[1]
        for a in ALPHAS:
            name="configured_plus_frozen_a"+str(round(a*100))
            l=f[name]
            expected=(1-a)*np.sum((d*w)**2)/s[CONFIG]+a*np.sum((d/sd@t)**2)/s[WINNER]
            self.assertAlmostEqual(np.sum((d/sd@l)**2),expected)
            self.assertAlmostEqual(mean_pair_squared_distance(cal/sd@l),1.)
            self.assertEqual(np.linalg.matrix_rank(l),23)
            self.assertAlmostEqual(sum(c[name]["calibration_mean_squared_distance_share"].values()),1.)
        self.assertAlmostEqual(c[CONFIG]["coefficient_share"]["tempo"],.6359837864654193)
    def test_shared_reference_replay(self):
        rng=np.random.default_rng(7)
        tr=rng.random((40,23));v=rng.random((18,23))
        g=rng.random((18,87));m=rng.random((18,56));groups=np.arange(18)//3
        base=evaluate(tr,v,g,m,groups,ks=(2,4),extra_transforms={"old":np.eye(23)})
        ext=evaluate(tr,v,g,m,groups,ks=(2,4),extra_transforms={"new":np.eye(23)})
        err,counts=replay_shared(ext,base,METHODS+("new",))
        self.assertLessEqual(err,1e-10)
        self.assertEqual(set(counts.values()),{10})
