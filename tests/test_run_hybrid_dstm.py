import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import run_hybrid_dstm as h
from dstm_simulation import Policy,Request,simulate

class HybridTests(unittest.TestCase):
    def test_archive(self):
        r=h.read_bound(h.ARCHIVE/"ds-04a-diagnostics.json",h.DS04_SHA)
        self.assertEqual(r["unique_playlist_tracks"],160)

    def test_geometry(self):
        rng=np.random.default_rng(42)
        x=rng.random((8,23))
        g=rng.random((8,87));g/=np.linalg.norm(g,axis=1)[:,None]
        m=rng.random((8,56));m/=np.linalg.norm(m,axis=1)[:,None]
        w=np.linspace(.3,5.,23)
        p={"multipliers":np.ones(23)*2,"scales":[2.,.4]}
        nq={"group_contributions":{"configured_static_projection":{"raw_coordinate_multipliers":w},
             "configured_plus_frozen_a10":{"raw_coordinate_multipliers":w*.5}},
             "calibration_scales":{"configured_static_projection":3.}}
        z=h.geometries(x,g,m,p,nq)
        u=((x[0]-x[1])**2).sum()/2
        e=(((g[0]-g[1])**2).sum()+((m[0]-m[1])**2).sum())/8/.4
        c=(((x[0]-x[1])*w)**2).sum()/3
        for n,v in {"U":u,"E":e,"C":c,"H25":.975*u+.025*e,"H50":.95*u+.05*e,"CH":.99*c+.01*e}.items():
            self.assertAlmostEqual(((z[n][0]-z[n][1])**2).sum(),v)
        for n in z:
            self.assertAlmostEqual(np.mean(((z[n][2]-z[n][:2])**2).sum(axis=1))-((z[n][2]-z[n][:2].mean(axis=0))**2).sum(),
                                   np.mean(((z[n][:2]-z[n][:2].mean(axis=0))**2).sum(axis=1)))

    def test_strict_selector_and_ties(self):
        def row(i,title,artist,album):
            return (i+1,str(i),title,artist,artist,album,"g",180,0)
        rows=[row(0,"seed","a","a"),row(1,"SEED","b","b"),row(2,"other","A","c"),
              row(3,"three","c","d"),row(4,"four","c","e"),row(5,"five","d","f")]
        z=np.array([[0.],[.1],[.2],[.3],[.3],[.4]])
        p=Policy(target_tracks=4,previous_count=100,no_repeat_artist=8,no_repeat_album=8,batch_size=3)
        s=h.Selector(z,rows)
        self.assertEqual(s(Request(("0",),("0",),3,p)),("3","5"))
        a=simulate(("0",),set(map(str,range(6))),p,s)
        b=simulate(("0",),set(map(str,range(6))),p,h.Selector(z,rows))
        self.assertEqual(a,b)
        self.assertEqual(a.status,"NO_NEW_CANDIDATES")
        self.assertEqual(a.playlist,("0","3","5"))

    def test_pair(self):
        q=list(map(str,range(50)))
        r=q[:];r[3],r[4]=r[4],r[3]
        p=h.pair(q,r)
        self.assertEqual(p["generated_overlap"],1.)
        self.assertEqual(p["same_generated_position_count"],45)
        self.assertEqual(p["first_divergent_playlist_position"],4)
