import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from dstm_simulation import Policy, simulate, aggregate, native_response

class DstmTests(unittest.TestCase):
    def test_strict_queue_tail_and_refill_threshold(self):
        catalog={str(i) for i in range(20)}
        calls=[]
        def backend(req):
            calls.append(req)
            return ("3","4","5") if len(calls)==1 else ("6","7","8")
        p=Policy(seed_count=3,previous_count=4,batch_size=3,refill_threshold=2,target_tracks=8)
        r=simulate(("0","1","2"),catalog,p,backend)
        self.assertEqual(r.playlist,tuple(map(str,range(8))))
        self.assertEqual([x.play_index for x in r.refills],[1,4])
        self.assertEqual(calls[0].seeds,("2","1","0"))
        self.assertEqual(calls[1].seeds,("5","4","3"))
        self.assertEqual(calls[1].previous,("5","4","3","2"))
        self.assertEqual(calls[1].count,3)
        self.assertEqual(r.refills[-1].appended,("6","7"))
        self.assertEqual(aggregate(r)["returned_candidates"],6)
        self.assertEqual(aggregate(r)["appended_tracks"],5)

    def test_duplicate_accounting_and_stop(self):
        calls=[]
        def backend(req):
            calls.append(req)
            return ("PRIVATE_A","PRIVATE_B","PRIVATE_B") if len(calls)==1 else ("PRIVATE_B",)
        p=Policy(seed_count=1,previous_count=0,batch_size=3,target_tracks=5)
        r=simulate(("PRIVATE_A",),{"PRIVATE_A","PRIVATE_B"},p,backend)
        self.assertEqual(r.status,"NO_NEW_CANDIDATES")
        self.assertEqual(r.playlist,("PRIVATE_A","PRIVATE_B"))
        self.assertEqual(calls[0].previous,())
        self.assertEqual(aggregate(r)["discarded_duplicates"],3)
        self.assertNotIn("PRIVATE",json.dumps(aggregate(r)))

    def test_invalid_candidate_or_payload_refused(self):
        p=Policy(target_tracks=2)
        with self.assertRaises(ValueError):
            simulate(("A",),{"A","B"},p,lambda _:("C",))
        with self.assertRaises(ValueError):
            simulate(("A",),{"A","B"},p,lambda _:("B",)*6)
        with self.assertRaises(ValueError):
            Policy(previous_count=1,no_repeat_artist=2)
        with self.assertRaises(ValueError):
            native_response([{"file":"A","sim":float("nan")}],1)
        with self.assertRaises(ValueError):
            native_response([{"file":"A","sim":0,"unknown":0}],1)

    def test_native_payload_and_response(self):
        def backend(req):
            d=req.native_payload()
            self.assertEqual(d["tracks"],["A"])
            self.assertEqual(d["previous"],["A"])
            self.assertEqual(d["adaptiveweights"],1)
            self.assertEqual(d["learnedblend"],25)
            self.assertEqual(d["count"],5)
            self.assertEqual(d["shuffle"],0)
            self.assertEqual(d["artist_repeat_mode"],"exact_bliss_credit")
            self.assertEqual(d["genregroups"],[])
            self.assertFalse(any(k.endswith("snapshot") for k in d))
            return native_response([{"file":"B","sim":0.1}],req.count)
        r=simulate(("A",),{"A","B"},Policy(adaptive=True,learned_percent=25,target_tracks=2),backend)
        self.assertEqual(r.playlist,("A","B"))
        self.assertEqual(r.status,"TARGET_REACHED")

    def test_same_initial_state_different_engines(self):
        c=set("ABCDE")
        p=Policy(target_tracks=3,batch_size=2)
        a=simulate(("A",),c,p,lambda _:("B","C"))
        b=simulate(("A",),c,p,lambda _:("D","E"))
        self.assertEqual(a.refills[0].seeds,b.refills[0].seeds)
        self.assertNotEqual(a.playlist,b.playlist)
        self.assertEqual(aggregate(a),aggregate(b))

if __name__=="__main__":
    unittest.main()
