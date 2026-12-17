import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from full_library_blend_geometry import (mean_pair_squared_distance, learned_scales,
    learned_blend_transform,teacher_coordinates,direct_blend_coordinates,select_pure_arm,
    SCATTER_ARMS,AXIS_ARMS)

class BlendTests(unittest.TestCase):
    def test_exact_pair_mean_and_translation(self):
        x=np.array([[0.,2.],[1.,4.],[-3.,0.],[8.,-2.]])
        brute=np.mean([np.sum((x[i]-x[j])**2) for i in range(len(x)) for j in range(i)])
        self.assertAlmostEqual(mean_pair_squared_distance(x),brute)
        self.assertAlmostEqual(mean_pair_squared_distance(x+1e6),brute)

    def test_rank_deficient_learned_blend_and_scaling(self):
        rng=np.random.default_rng(42)
        z=rng.normal(size=(80,23))
        sd=np.geomspace(.03,.25,23)
        t=rng.normal(size=(23,4))
        s0,s1=learned_scales(z,sd,t)
        d=z[2]-z[5]
        for a in (0.,.25,.5,.75,1.):
            l=learned_blend_transform(sd,t,s0,s1,a)
            cost=float(np.sum((d@l)**2))
            expected=(1-a)*np.sum((d*sd)**2)/s0+a*np.sum((d@t)**2)/s1
            self.assertAlmostEqual(cost,expected,places=12)
            self.assertAlmostEqual(mean_pair_squared_distance(z@l),1.,places=12)
            self.assertEqual(np.linalg.matrix_rank(l),23 if a<1 else 4)
            l2=learned_blend_transform(sd,7*t,s0,49*s1,a)
            np.testing.assert_allclose(l@l.T,l2@l2.T,rtol=1e-12,atol=1e-12)

    def test_teacher_and_direct_blend_exact_cost(self):
        rng=np.random.default_rng(7)
        g=rng.random((20,87));m=rng.random((20,56));raw=rng.normal(size=(20,23))
        y=teacher_coordinates(g,m)
        ga=g[0]-g[0].mean();gb=g[1]-g[1].mean()
        ma=m[0]-m[0].mean();mb=m[1]-m[1].mean()
        expected=(2-ga@gb/(np.linalg.norm(ga)*np.linalg.norm(gb))
                    -ma@mb/(np.linalg.norm(ma)*np.linalg.norm(mb)))/4
        self.assertAlmostEqual(np.sum((y[0]-y[1])**2),expected)
        s0=mean_pair_squared_distance(raw);st=mean_pair_squared_distance(y)
        for a in (0.,.25,.5,.75,1.):
            b=direct_blend_coordinates(raw,y,s0,st,a)
            self.assertAlmostEqual(mean_pair_squared_distance(b),1.)
            self.assertAlmostEqual(np.sum((b[0]-b[1])**2),
                                   (1-a)*np.sum((raw[0]-raw[1])**2)/s0+a*expected/st)

    def test_refuses_invalid_calibration(self):
        for x in (np.ones((2,3)),np.zeros((1,3)),np.array([[1,np.nan],[0,2]])):
            with self.assertRaises(ValueError):
                mean_pair_squared_distance(x)
        with self.assertRaises(ValueError):
            teacher_coordinates(np.full((3,87),.5),np.full((3,56),.5))
        with self.assertRaises(ValueError):
            learned_blend_transform(np.ones(2),np.eye(2),0,1,.5)
        with self.assertRaises(ValueError):
            learned_blend_transform(np.ones(2),np.eye(2),1,1,1.5)

    def test_deterministic_pure_arm_selection(self):
        candidates=SCATTER_ARMS+AXIS_ARMS
        report={"schema":"wp3-flr05-local-scatter-v1","status":"PASS",
                "methods":list(candidates),"models":dict.fromkeys(candidates,{})}
        overlap={"equal_head_cost__"+n:{"20":{"group_macro":.02}} for n in candidates}
        report["scopes"]={"other_identity_groups":{"overlap":overlap}}
        self.assertEqual(select_pure_arm(report,SCATTER_ARMS),min(SCATTER_ARMS))
        overlap["equal_head_cost__scatter_track_r8"]["20"]["group_macro"]=.03
        self.assertEqual(select_pure_arm(report,SCATTER_ARMS),"scatter_track_r8")
        self.assertEqual(select_pure_arm(report,AXIS_ARMS),min(AXIS_ARMS))
        report["status"]="FAIL"
        with self.assertRaises(ValueError):
            select_pure_arm(report,SCATTER_ARMS)
