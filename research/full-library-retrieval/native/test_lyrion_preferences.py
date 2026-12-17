import json
from pathlib import Path
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from observe_lyrion_preferences import Client, Refuse, endpoint, observe, KEYS

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.requests.append(d)
        cmd=d["params"][1]
        if cmd==["version","?"]:
            result={"_version":"9.2.0"}
        else:
            k=cmd[1].split(":")[1]
            v=self.server.prefs.get(k)
            if self.server.change and k=="weight_tempo" and len(self.server.requests)>9:
                v=8
            result={"_p2":v}
        raw=json.dumps({"id":d["id"],"result":result,"ignored":"DO_NOT_EXPORT"}).encode()
        self.send_response(200)
        self.send_header("Content-Length",str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

class RpcTests(unittest.TestCase):
    def setUp(self):
        self.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        self.server.requests=[]
        self.server.prefs=dict(zip(KEYS,[4,30,9,57,0,1,3,1]))
        self.server.change=False
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.c=Client("http://127.0.0.1:"+str(self.server.server_port))
    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
    def test_exact_queries_and_unit_projection(self):
        r=observe(self.c)
        self.assertEqual(len(self.server.requests),18)
        self.assertEqual(r["source_projection_coordinate_multipliers"],[1.]*23)
        self.assertTrue(r["source_projection_unit_weights"])
        self.assertFalse(r["effective_request_metric_verified"])
        self.assertNotIn("DO_NOT_EXPORT",json.dumps(r))
        self.assertTrue(all(x["params"][1][-1]=="?" for x in self.server.requests))
    def test_missing_is_unknown(self):
        self.server.prefs.pop("weight_tempo")
        self.server.prefs["use_forest"]="SECRET"
        r=observe(self.c)
        self.assertIsNone(r["source_projection_coordinate_multipliers"])
        self.assertIsNone(r["preferences"]["use_forest"])
        self.assertNotIn("SECRET",json.dumps(r))
    def test_changing_snapshot_refused(self):
        self.server.change=True
        with self.assertRaises(Refuse):
            observe(self.c)
    def test_command_and_endpoint_allowlist(self):
        with self.assertRaises(Refuse):
            self.c.query(["pref","plugin.blissmixer:weight_tempo","7"],"_p2")
        self.assertEqual(self.server.requests,[])
        for url in ("http://example.org:9000","http://192.168.1.1","http://u:p@192.168.1.1:9000",
                    "http://192.168.1.1:9000/other","https://192.168.1.1:9000"):
            with self.assertRaises(Refuse):
                endpoint(url)

if __name__=="__main__":
    unittest.main()
