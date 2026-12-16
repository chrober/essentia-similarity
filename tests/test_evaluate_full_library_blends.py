import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from evaluate_full_library_baselines import evaluate,METHODS
from learn_full_library_diagonal import compare_prior,ARMS
from evaluate_full_library_blends import make_grid,shortlist,RAW,TEACHER
from full_library_blend_geometry import SCATTER_ARMS,AXIS_ARMS

class FullBlendTests(unittest.TestCase):
    def test_grid_and_reference_replay(self):
        rng=np.random.default_rng(42)
        train=rng.random((40,23));val=rng.random((18,23))
        g=rng.random((18,87));m=rng.random((18,56))
        cg=rng.random((30,87));cm=rng.random((30,56));z=rng.normal(size=(30,23))
        groups=np.arange(18)//3
        diag={n:np.full(23,1/23) for n in ARMS}
        transforms={n:np.eye(23)[:,:4] for n in SCATTER_ARMS+AXIS_ARMS}
        transforms["mahalanobis_shrinkage"]=np.eye(23)
        pure={"schema":"wp3-flr05-local-scatter-v1","status":"PASS","models":transforms,"methods":list(transforms),
              "scopes":{"other_identity_groups":{"overlap":{"equal_head_cost__"+n:{"20":{"group_macro":.02}} for n in transforms}}}}
        selected,scales,grid,factors,direct=make_grid(z,train.std(0),cg,cm,diag,transforms,pure)
        self.assertEqual(len(grid),18)
        self.assertEqual(len(factors),15)
        self.assertEqual(len(direct),3)
        base=evaluate(train,val,g,m,groups,ks=(2,4),extra_weights=diag)
        ext=evaluate(train,val,g,m,groups,ks=(2,4),extra_weights=diag,
                     extra_transforms=factors,direct_blends={**direct,"raw_endpoint":(0,1,1),"teacher_endpoint":(1,1,1)})
        self.assertLessEqual(compare_prior(ext,base),1e-10)
        for scope in ext["scopes"].values():
            self.assertEqual(scope["overlap"][RAW+"__raw_endpoint"]["4"]["query_macro"],1.)
            self.assertEqual(scope["overlap"][TEACHER+"__teacher_endpoint"]["4"]["query_macro"],1.)
        partial=evaluate(train,val,g,m,groups,ks=(2,4),direct_blends=direct,
                         reference_pairs=[(RAW,"direct_hybrid_a25"),(TEACHER,"direct_hybrid_a25")])
        self.assertEqual(len(partial["scopes"]["other_identity_groups"]["overlap"]),2)

    def test_shortlist_constraint_and_tie(self):
        grid={"a":{"family":"bliss_only","alpha":.5},"b":{"family":"bliss_only","alpha":.25},
              "c":{"family":"bliss_only","alpha":.75},"d":{"family":"direct_hybrid","alpha":.25}}
        o={RAW+"__"+TEACHER:{"20":{"group_macro":.02}}}
        for name,score,retain in (("a",.03,.8),("b",.03,.7),("c",.1,.69),("d",.019,.9)):
            o[TEACHER+"__"+name]={"20":{"group_macro":score}}
            o[RAW+"__"+name]={"20":{"group_macro":retain}}
        rows,selected=shortlist({"scopes":{"other_identity_groups":{"overlap":o}}},grid)
        self.assertEqual(selected,{"bliss_only":"b","direct_hybrid":None})
        self.assertFalse(rows["c"]["eligible"])
