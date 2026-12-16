import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from evaluate_full_library_baselines import center_unit, top_order, fit_scaling, evaluate

class BaselineTests(unittest.TestCase):
    def test_geometry_and_boundary_tie(self):
        a=np.array([[.75,.5,.25,0],[.5,.75,0,.25],[.5,.5,.5,.5]])
        z,valid=center_unit(a)
        self.assertEqual(valid.tolist(),[True,True,False])
        self.assertAlmostEqual((z[0]@z[1]+1)/2,.8)
        self.assertEqual(top_order(np.array([2.,1.,1.,1.]),np.ones(4,dtype=bool),2).tolist(),[1,2])
        with self.assertRaises(ValueError):
            fit_scaling(np.ones((3,2)))
    def test_exhaustive_common_coverage_and_group_exclusion(self):
        rng=np.random.default_rng(42)
        train=rng.random((30,23))
        x=rng.random((12,23))
        g=rng.random((12,87))
        m=rng.random((12,56))
        g[-1]=.5
        result=evaluate(train,x,g,m,[i//3 for i in range(12)],ks=(2,4))
        self.assertEqual(result["common_geometry_valid"],11)
        for scope in result["scopes"].values():
            self.assertEqual(scope["queries"],11)
            self.assertEqual(scope["requested_queries"],12)
            for pair in scope["overlap"].values():
                for v in pair.values():
                    self.assertTrue(0<=v["query_macro"]<=1)
                    self.assertTrue(0<=v["group_macro"]<=1)
        for v in result["scopes"]["other_identity_groups"]["same_group_neighbor_fraction_query_macro"].values():
            self.assertEqual(v,{"2":0.0,"4":0.0})
