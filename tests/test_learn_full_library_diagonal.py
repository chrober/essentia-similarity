import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from learn_full_library_diagonal import project,fit,build_triplets,compare_prior,FLOOR
from evaluate_full_library_baselines import evaluate

class DiagonalTests(unittest.TestCase):
    def test_projection_and_known_signal(self):
        w=project(np.array([2.,-3.,1.]))
        self.assertAlmostEqual(w.sum(),1.)
        self.assertTrue((w>=FLOOR).all())
        x=np.tile([3.,-1.,-1.],(80,1))
        weights=np.full(80,1/80)
        w,info=fit(x,weights)
        self.assertTrue(info["converged"])
        self.assertGreater(w[0],w[1])
        self.assertAlmostEqual(w[1],w[2])
        self.assertLess(info["final_objective"],info["initial_objective"])
    def test_mining_and_group_weights(self):
        rng=np.random.default_rng(42)
        n=200
        z=rng.normal(size=(n,23))
        g=rng.random((n,87))
        m=rng.random((n,56))
        groups=np.array([0]*40+[1]*60+[2]*50+[3]*50)
        x,weights,info=build_triplets(z,g,m,groups)
        self.assertEqual(len(x),info["sampled_anchors"]*40)
        self.assertEqual(info["training_groups"],4)
        self.assertEqual(info["track_weighted_largest_group_mass"],.3)
        self.assertEqual(info["group_weighted_largest_group_mass"],.25)
        self.assertTrue(np.allclose([v.sum() for v in weights],1))
        xx,ww,ii=build_triplets(z,g,m,groups)
        np.testing.assert_array_equal(x,xx)
        np.testing.assert_array_equal(weights,ww)
        self.assertEqual(info,ii)
    def test_extended_evaluation_preserves_baselines(self):
        rng=np.random.default_rng(13)
        train=rng.random((40,23))
        v=rng.random((15,23))
        g=rng.random((15,87))
        m=rng.random((15,56))
        groups=np.arange(15)//3
        base=evaluate(train,v,g,m,groups,ks=(2,4))
        extended=evaluate(train,v,g,m,groups,ks=(2,4),extra_weights={"unit_copy":np.ones(23)})
        self.assertLessEqual(compare_prior(extended,base),1e-10)
        for s in extended["scopes"].values():
            self.assertEqual(s["overlap"]["bliss_train_standardized__unit_copy"]["4"]["query_macro"],1.)
