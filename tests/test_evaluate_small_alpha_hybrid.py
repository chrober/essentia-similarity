import sys
import unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from evaluate_small_alpha_hybrid import build_direct_grid,RAW,CONFIG,TEACHER,ALPHAS,NQ_SHA
from evaluate_full_library_baselines import evaluate,fit_scaling,center_unit,top_order
from learn_full_library_diagonal import compare_prior
from full_library_blend_geometry import mean_pair_squared_distance,teacher_coordinates
from benchmark_independent_engines import file_digest

class HybridTests(unittest.TestCase):
    def test_archive_binding(self):
        self.assertEqual(file_digest(ROOT/"research/full-library-retrieval/data/nq-03a-static.json").hex(),NQ_SHA)

    def test_grid_scales_and_old_controls(self):
        rng=np.random.default_rng(42)
        tr=rng.random((40,23));cal=rng.random((30,23))
        mu,sd=fit_scaling(tr)
        w=np.linspace(.3,5.,23)
        g=rng.random((30,87));m=rng.random((30,56))
        old={RAW:mean_pair_squared_distance(((cal-mu)/sd)*sd),
             TEACHER:mean_pair_squared_distance(teacher_coordinates(g,m))}
        prior={CONFIG:mean_pair_squared_distance(cal*w)}
        scales,specs,grid=build_direct_grid(cal,mu,sd,w,g,m,old,prior)
        self.assertEqual(len(specs),11)
        self.assertEqual(len(grid),11)
        self.assertEqual(scales,{**old,**prior})
        for name,info in grid.items():
            self.assertEqual(info["alpha"],specs[name][-3])
            self.assertEqual(specs[name][-2],scales[info["base"]])
        self.assertEqual([x["alpha"] for x in grid.values() if not x["replay_control"]],list(ALPHAS)*2)
        old[RAW]*=2
        with self.assertRaises(ValueError):
            build_direct_grid(cal,mu,sd,w,g,m,old,prior)

    def test_named_base_retrieval_and_legacy_parity(self):
        rng=np.random.default_rng(8)
        tr=rng.random((40,23));x=rng.random((18,23))
        g=rng.random((18,87));m=rng.random((18,56));groups=np.arange(18)//3
        _,sd=fit_scaling(tr)
        w=np.linspace(.3,5.,23)
        kw={"ks":(2,4),"extra_transforms":{CONFIG:np.diag(sd*w)}}
        old=evaluate(tr,x,g,m,groups,**kw,direct_blends={"old":(.25,1.,1.)})
        new=evaluate(tr,x,g,m,groups,**kw,direct_blends={"old":(.25,1.,1.),
            "same":(RAW,.25,1.,1.),"cfg":(CONFIG,.05,1.,1.),
            "cfg0":(CONFIG,0.,1.,1.),"cfg1":(CONFIG,1.,1.,1.)})
        self.assertEqual(compare_prior(new,old),0.)
        gu,_=center_unit(g);mu,_=center_unit(m)
        tc=(2-gu@gu.T-mu@mu.T)/4
        raw=((x[:,None,:]-x[None,:,:])*w)**2
        cd=raw.sum(axis=2)
        cost=.95*cd+.05*tc
        for scope,s in new["scopes"].items():
            o=s["overlap"]
            for k in (2,4):
                self.assertEqual(o["old__same"][str(k)]["group_macro"],1.)
                self.assertEqual(o[CONFIG+"__cfg0"][str(k)]["group_macro"],1.)
                self.assertEqual(o[TEACHER+"__cfg1"][str(k)]["group_macro"],1.)
                expected=[]
                for i in range(len(x)):
                    allowed=np.arange(len(x))!=i
                    if scope=="other_identity_groups":
                        allowed &= groups!=groups[i]
                    a=top_order(cost[i],allowed,k)
                    b=top_order(tc[i],allowed,k)
                    expected.append(len(set(a)&set(b))/k)
                self.assertAlmostEqual(o[TEACHER+"__cfg"][str(k)]["query_macro"],np.mean(expected))
        for bad in ((TEACHER,.05,1.,1.),("unknown",.05,1.,1.),(CONFIG,.05,0.,1.)):
            with self.assertRaises(ValueError):
                evaluate(tr,x,g,m,groups,**kw,direct_blends={"bad":bad})
