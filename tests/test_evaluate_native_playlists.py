import json
from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import evaluate_native_playlists as d

class DiagnosticsTests(unittest.TestCase):
    def test_archive(self):
        d.check_report(d.read_bound(d.ARCHIVE/"ds-02b-native.json",d.REPORT_SHA))
    def test_geometry_and_blocks(self):
        x=np.arange(50,dtype=float)[:,None]*np.ones((1,23))
        g=np.tile([1.,0.],(50,1))
        m=np.tile([0.,1.],(50,1))
        meta=[(i,str(i),"title","artist"+str(i%4),"credit","album","genre",180,0) for i in range(50)]
        r=d.summarize(x,g,m,meta,list(range(50)))
        self.assertEqual(r["adjacent"]["bliss_unit_squared"]["mean"],23.)
        self.assertEqual(r["adjacent"]["tempo_coordinate_absolute"]["mean"],1.)
        self.assertEqual(r["adjacent"]["genre_centered_cost"]["max"],0.)
        self.assertEqual(r["initial_seed_distance"]["tempo_coordinate_absolute"]["mean"],25.)
        self.assertEqual([v["tracks"] for v in r["blocks"]],[10,10,10,10,7])
        self.assertEqual(r["artist_credit"]["repeat_within_previous_8"],46)
        self.assertEqual(r["album_credit"]["unique_generated"],1)
        self.assertEqual(r["duration_seconds_known_generated"],8460)
    def test_pairwise_and_private_contract(self):
        q=list(map(str,range(50)))
        r={"snapshot_sha256":"a"*64}
        o={"schema":"ds02b-private-playlists-v1","scope":"known_validation","mixer_revision":d.REV,
           "snapshot_sha256":"a"*64,"seeds":q[:3],"arms":{n:[q[:],q[:]] for n in d.ARMS}}
        out=d.check_playlists(o,r,q[:3],set(q))
        p=d.compare(out)
        self.assertEqual(len(p),6)
        self.assertTrue(all(v["shared_generated_tracks"]==47 and v["first_divergent_playlist_position"] is None for v in p.values()))
        o["arms"][d.ARMS[1]][0][3:5]=q[3:5][::-1]
        with self.assertRaises(ValueError):
            d.check_playlists(o,r,q[:3],set(q))
        o["arms"][d.ARMS[1]][1]=o["arms"][d.ARMS[1]][0][:]
        p=d.compare(d.check_playlists(o,r,q[:3],set(q)))
        self.assertEqual(p[d.ARMS[0]+"__"+d.ARMS[1]]["same_generated_position_count"],45)
        self.assertEqual(p[d.ARMS[0]+"__"+d.ARMS[1]]["first_divergent_playlist_position"],4)
    def test_unknown_credits(self):
        self.assertEqual(d.identity_stats(["x","x","x",None,"x"])["missing_generated"],1)
        self.assertEqual(d.identity_stats(["x","x","x",None,"x"])["repeat_within_previous_8"],1)
