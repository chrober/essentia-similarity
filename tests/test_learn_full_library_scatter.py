import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from learn_full_library_scatter import regularize, covariance_control, pair_scatter, scatter_models
from learn_full_library_diagonal import build_triplets,compare_prior
from evaluate_full_library_baselines import evaluate

class ScatterTests(unittest.TestCase):
    def test_scatter_direction_and_psd(self):
        # The lowest generalized ratio is along a rotated direction.
        q=np.eye(23)
        q[:2,:2]=np.array([[1,1],[-1,1]])/np.sqrt(2)
        p=q@np.diag(np.arange(1,24.))@q.T
        n=np.eye(23)
        arms,info=scatter_models(p,n,ranks=(1,2,4,8))
        t=arms["r1"]
        self.assertAlmostEqual(abs(t[:,0]@q[:,0]),1.)
        self.assertLess(info["whitening_max_abs_residual"],1e-8)
        for name,t in arms.items():
            m=t@t.T
            self.assertAlmostEqual(np.trace(m),1.)
            self.assertGreaterEqual(np.linalg.eigvalsh(m)[0],-1e-12)
            self.assertEqual(np.linalg.matrix_rank(m,tol=1e-10),t.shape[1])
        self.assertLessEqual(info["variants"]["r4"]["mean_generalized_ratio"],
                             info["variants"]["axis_r4"]["mean_generalized_ratio"]+1e-12)
    def test_pair_mining_replay_and_weighted_scatter(self):
        rng=np.random.default_rng(42)
        z=rng.normal(size=(200,23));g=rng.random((200,87));m=rng.random((200,56))
        groups=np.repeat(np.arange(4),50)
        x,w,s=build_triplets(z,g,m,groups)
        b=[]
        xx,ww,ss=build_triplets(z,g,m,groups,pair_blocks=b)
        p=np.concatenate([a for a,_ in b]);n=np.concatenate([a for _,a in b])
        np.testing.assert_array_equal(x,xx)
        np.testing.assert_array_equal(w,ww)
        np.testing.assert_array_equal(n*n-p*p,x)
        self.assertEqual(s,ss)
        pp,nn=pair_scatter(p,n,w[0])
        np.testing.assert_allclose(np.diag(nn-pp),w[0]@x,atol=1e-12)
    def test_covariance_and_evaluator_replay(self):
        rng=np.random.default_rng(13)
        train=rng.random((40,23));v=rng.random((15,23))
        g=rng.random((15,87));m=rng.random((15,56));groups=np.arange(15)//3
        t=covariance_control(train)
        self.assertEqual(np.linalg.matrix_rank(t),23)
        base=evaluate(train,v,g,m,groups,ks=(2,4),extra_weights={"d":np.ones(23)})
        extended=evaluate(train,v,g,m,groups,ks=(2,4),extra_weights={"d":np.ones(23)},extra_transforms={"copy":np.eye(23),"cov":t})
        self.assertLessEqual(compare_prior(extended,base),1e-10)
        for s in extended["scopes"].values():
            self.assertEqual(s["overlap"]["d__copy"]["4"]["query_macro"],1.)
