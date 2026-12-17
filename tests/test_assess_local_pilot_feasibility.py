import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import assess_local_pilot_feasibility as h

class FeasibilityTests(unittest.TestCase):
    def test_strict_group_disjoint_and_deterministic(self):
        groups=np.arange(100)
        def orders(i,methods,depth):
            ids=np.flatnonzero(groups!=groups[i])
            return ids[:depth],ids[-depth:]
        a,s=h.plan(groups,orders,trials=2,depth=25)
        b,t=h.plan(groups,orders,trials=2,depth=25)
        self.assertEqual((a,s),(b,t))
        self.assertEqual(len(a),8)
        self.assertEqual(s["selected_groups"],24)
        self.assertEqual(s["reserved_anchor_groups"],8)
        used=[groups[i] for _,a,b,c in a for i in (a,b,c)]
        self.assertEqual(len(used),len(set(used)))

    def test_identical_and_capacity(self):
        groups=np.arange(100)
        def orders(i,methods,depth):
            x=np.flatnonzero(groups!=groups[i])[:depth]
            return x,x
        a,s=h.plan(groups,orders,trials=2,depth=10)
        self.assertEqual(a,[])
        self.assertEqual(sum(r["identical_top_k"] for r in s["contrast_counts"]),8)
        with self.assertRaises(ValueError):
            h.plan(np.arange(280),orders,trials=24,depth=20)

    def test_rankings_against_direct_costs(self):
        rng=np.random.default_rng(42)
        x=rng.random((40,23));g=rng.random((40,87));m=rng.random((40,56))
        groups=np.arange(40)//2
        p={"multipliers":np.linspace(.5,2.,23),"scales":[2.,.3]}
        w=np.linspace(.3,5.,23);ct=np.ones(23)
        nq={"group_contributions":{"configured_static_projection":{"raw_coordinate_multipliers":w},
              "configured_plus_frozen_a10":{"raw_coordinate_multipliers":ct}},
              "calibration_scales":{"configured_static_projection":3.}}
        order=h.rankings(x,g,m,groups,p,nq)
        gu,mu,*_=h.rank_inputs(x,g,m,p,nq)
        i=3
        c=((x-x[i])*w)**2
        teacher=(((gu-gu[i])**2).sum(axis=1)+((mu-mu[i])**2).sum(axis=1))/8/.3
        expected=.99*c.sum(axis=1)/3+.01*teacher
        a,b=order(i,("C","CH"),10)
        np.testing.assert_array_equal(b,h.top_order(expected,groups!=groups[i],10))
        self.assertTrue(all(groups[j]!=groups[i] for j in a))
