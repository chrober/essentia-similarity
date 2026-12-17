import sqlite3
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import prepare_dstm_playback as p

class PlaybackTests(unittest.TestCase):
    def test_exact_identity(self):
        i=sqlite3.connect(":memory:");l=sqlite3.connect(":memory:")
        self.addCleanup(i.close);self.addCleanup(l.close)
        i.execute("CREATE TABLE track_identity(database_file TEXT,lms_track_id INTEGER,lms_urlmd5 TEXT,recording_mbid TEXT)")
        l.execute("CREATE TABLE tracks(id INTEGER,url TEXT,urlmd5 TEXT,musicbrainz_id TEXT,remote INTEGER,audio INTEGER)")
        i.execute("INSERT INTO track_identity VALUES ('Key',1,?,NULL)",("a"*32,))
        l.execute("INSERT INTO tracks VALUES (1,'file:///mnt/music/example.mp3',?,NULL,0,1)",("a"*32,))
        self.assertEqual(p.map_keys({"Key"},i,l),{"Key":{"id":1,"url":"file:///mnt/music/example.mp3"}})
        with self.assertRaises(ValueError):
            p.map_keys({"key"},i,l)
        l.execute("UPDATE tracks SET urlmd5=?",("b"*32,))
        with self.assertRaises(ValueError):
            p.map_keys({"Key"},i,l)

    def test_endpoint_and_mutation_refusal(self):
        self.assertEqual(p.endpoint("http://192.168.1.1:9000"),("192.168.1.1",9000))
        for bad in ("http://example.com:9000","http://8.8.8.8:9000","https://192.168.1.1:9000","http://192.168.1.1:9000/x"):
            with self.assertRaises(ValueError):
                p.endpoint(bad)
        c=p.Client("http://192.168.1.1:9000")
        for cmd in (["playlistcontrol","cmd:load","track_id:1"],["playlist","clear"],["playerpref","plugin.dontstopthemusic:provider",0]):
            with self.assertRaises(ValueError):
                c.query("aa:bb",cmd)
        self.assertEqual(c.counter,0)

    def test_live_exact_url_and_scan(self):
        class Fake:
            def query(self,player,cmd):
                return {"count":1,"titles_loop":[{"id":1,"url":"file:///a.mp3"}]}
        f=Fake()
        self.assertEqual(p.verify_live(f,[{"id":1,"url":"file:///a.mp3"},{"id":1,"url":"file:///b.mp3"}]),
                         {"verified":1,"missing_or_changed":1})
        self.assertFalse(p.local_url("https://example.com/"))
        self.assertFalse(p.local_url("file://remote/a.mp3"))

    def test_state_guard(self):
        class Fake:
            def query(self,player,cmd):
                if cmd[0]=="status":
                    return {"player_connected":1,"power":1,"mode":"stop","playlist_tracks":5,"playlist shuffle":0,"playlist repeat":0}
                if cmd[0]=="sync":
                    return {"_sync":"-"}
                if cmd[0]=="playerpref":
                    return {"_p2":0}
                return {"_p2":100}
        f=Fake()
        self.assertEqual(p.player_state(f,"aa:bb")[1],[])
        class Unknown(Fake):
            def query(self,player,cmd):
                if cmd[0]=="playerpref":
                    return {}
                return super().query(player,cmd)
        self.assertIn("dstm_enabled_or_unknown",p.player_state(Unknown(),"aa:bb")[1])

    def test_archive(self):
        r=p.read_bound(p.ARCHIVE/"ds-03a-hybrid.json",p.DS03_SHA)
        self.assertEqual(r["complete_arms"],list(p.METHODS))
