import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from learn_full_library_diagonal import project,fit,build_triplets,compare_prior,FLOOR,objective,hessian,REG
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

    def test_ill_conditioned_active_constraints(self):
        # Synthetic stress, not private library data. Large scale variation and
        # unequal sample weights exercise the failure mode of the first solver.
        rng=np.random.default_rng(20261216)
        x=rng.normal(size=(5000,23))*np.geomspace(1,1000,23)
        x[:,0]+=2
        weights=np.ones(len(x))
        weights[:100]*=100
        weights/=weights.sum()
        w,info=fit(x,weights)
        self.assertEqual(info["solver"],"active_set_damped_newton_v1")
        self.assertTrue(info["converged"])
        self.assertLessEqual(info["projected_gradient_inf_norm"],1e-8)
        self.assertLess(info["convex_objective_gap_upper_bound"],1e-7)
        self.assertLess(info["iterations"],100)
        self.assertAlmostEqual(w.sum(),1.)
        self.assertTrue((w>=FLOOR-1e-12).all())
        self.assertGreater(np.count_nonzero(w<=FLOOR+1e-10),0)
        val,grad=objective(x,weights,w)
        self.assertAlmostEqual(info["final_objective"],val)
        # Independent first-order certificate using explicit simplex vertices.
        vertices=np.full((23,23),FLOOR)+np.eye(23)*(1-23*FLOOR)
        gap=float(np.max((w-vertices)@grad))
        self.assertLessEqual(gap,1e-7)
        self.assertAlmostEqual(info["convex_objective_gap_upper_bound"],max(0,gap),places=10)

    def test_hessian_matches_finite_differences(self):
        rng=np.random.default_rng(11)
        x=rng.normal(size=(300,23))
        weights=np.full(300,1/300)
        w=np.full(23,1/23)
        direction=rng.normal(size=23)
        direction-=direction.mean()
        eps=1e-5
        _,gp=objective(x,weights,w+eps*direction)
        _,gm=objective(x,weights,w-eps*direction)
        h=hessian(x,weights,w)
        np.testing.assert_allclose(h@direction,(gp-gm)/(2*eps),rtol=1e-7,atol=1e-7)
        self.assertGreaterEqual(np.linalg.eigvalsh(h).min(),REG*23-1e-10)
