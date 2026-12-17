import json
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import bliss_essentia_covariance_cca as study


class CovarianceTest(unittest.TestCase):
    def test_known_independent_and_shared_axes(self):
        # Two orthogonal centered axes, identical to the teacher.
        x=np.array([-1.,-1.,1.,1.])
        y=np.array([-1.,1.,-1.,1.])
        cols=np.zeros((166,4))
        cols[0]=x+2
        cols[1]=y
        cols[23]=x
        cols[24]=y
        cols[110]=-x
        models={h:{"labels":[f"{h}-{i}" for i in range(n)]} for h,_,n in study.HEADS}
        report=study.diagnostics(cols,models)
        self.assertEqual(report["tempo"]["distinct_values"],2)
        b=report["internal"]["bliss"]
        self.assertAlmostEqual(b["sample_covariance"][0][0],4/3)
        self.assertEqual(b["pearson"][0][1],0)
        self.assertIsNone(b["pearson"][2][0])
        self.assertAlmostEqual(b["participation_ratio"],2)
        for arm in report["cca"]["genre"]:
            for s in arm["regularized_singular_values"]:
                self.assertAlmostEqual(s,1/(1+arm["ridge"]))
            for rho in arm["in_sample_canonical_variate_pearson"]:
                self.assertAlmostEqual(rho,1)
        self.assertAlmostEqual(report["cross_recomputed"]["moodtheme"][0][0],-1)
        self.assertEqual(study.verify_matrices(report["cross_recomputed"],report["cross_recomputed"]),0)
        with self.assertRaises(ValueError):
            study.verify_matrices({"a":[[None]]},{"a":[[0.0]]})
        with self.assertRaises(ValueError):
            study.verify_matrices({"a":[[0.1]]},{"a":[[0.2]]})
        self.assertEqual(cols[0].tolist(),[1,1,3,3])

    def test_rank_deficiency_and_disjoint_axes(self):
        x=np.array([[1.,1.],[1.,1.]])
        y=np.eye(2)
        cross=np.zeros((2,2))
        a=study.cca(x,y,cross,["x","duplicate"],["y","z"],0.1)
        self.assertEqual(a["regularized_singular_values"],[0.,0.])
        for r in a["in_sample_canonical_variate_pearson"]:
            self.assertTrue(r is None or r==0)
        with self.assertRaises(ValueError):
            study.inv_sqrt(np.array([[1.,2.],[2.,1.]]),0.1)


if __name__=="__main__":
    unittest.main()
