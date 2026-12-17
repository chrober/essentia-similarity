import copy
import json
import sys
import unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from evaluate_full_library_frozen_test import frozen_models, endpoint, FROZEN, WINNER, BLEND_SHA
from benchmark_independent_engines import file_digest

class FrozenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=ROOT/"research/full-library-retrieval/data"
        cls.d,cls.s,cls.b=[json.loads((p/n).read_text(encoding="utf-8")) for n in ("flr-04.json","flr-05.json","flr-06.json")]
        assert file_digest(p/"flr-06.json").hex()==BLEND_SHA
    def test_frozen_original(self):
        w,t=frozen_models(self.d,self.s,self.b)
        self.assertEqual(len(FROZEN),17)
        self.assertEqual(len(w),2)
        self.assertEqual(len(t),10)
        self.assertEqual(np.linalg.matrix_rank(t[WINNER]),23)
        self.assertTrue(endpoint(self.b)["both_criteria_met"])
    def test_refuses_changed_winner(self):
        b=copy.deepcopy(self.b)
        b["flr07_provisional_shortlist"]["bliss_only"]="blend_diagonal_group_weighted_a50"
        with self.assertRaises(ValueError):
            frozen_models(self.d,self.s,b)
    def test_refuses_changed_transform(self):
        b=copy.deepcopy(self.b)
        b["blend_models"][WINNER]["standardized_transform"][0][0]*=2
        with self.assertRaises(ValueError):
            frozen_models(self.d,self.s,b)
    def test_negative_endpoint_is_not_failure(self):
        b=copy.deepcopy(self.b)
        b["scopes"]["other_identity_groups"]["overlap"]["bliss_static_unit__"+WINNER]["20"]["group_macro"]=.69
        self.assertFalse(endpoint(b)["both_criteria_met"])
