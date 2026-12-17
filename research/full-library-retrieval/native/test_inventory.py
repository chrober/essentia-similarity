import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from observe_bliss_processes import validate

class InventoryTests(unittest.TestCase):
    def test_synthetic_proc_and_redaction(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            prefs=root/"prefs"
            (prefs/"plugin").mkdir(parents=True)
            (prefs/"plugin/blissmixer.prefs").write_text(
                "weight_tempo: 4\nuse_forest: '1'\npassword: SECRET_DO_NOT_EXPORT\nweight_chroma: 57\n")
            proc=root/"proc"
            proc.mkdir()
            def process(pid,comm,args):
                d=proc/str(pid)
                d.mkdir()
                (d/"comm").write_text(comm+"\n")
                (d/"cmdline").write_bytes(b"\0".join(v.encode() for v in args)+b"\0")
                (d/"stat").write_text(str(pid)+" ("+comm+") S "+" ".join(["0"]*30)+"\n")
                return d
            process(1,"perl",["perl","/test/slimserver.pl","--prefsdir",str(prefs),"--secret","PRIVATE"])
            d=process(2,"bliss-mixer",["/secret/bliss-mixer","--weights",",".join(["1"]*23),"--matrix","/private/model.json","--db","/secret/music.db"])
            b=root/"binary"
            b.write_bytes(b"\x7fELF\x02\x01"+b"\x00"*12+b"\xb7\x00"+b"\x00"*80)
            (d/"exe").symlink_to(b)
            d=process(3,"bliss-mixer-lab",["bliss-mixer-lab","--weights","BAD_SECRET"])
            (d/"exe").symlink_to(b)
            process(4,"unrelated",["secret","DO_NOT_EXPORT"])
            raw=subprocess.check_output(["perl","-e",'require $ARGV[0]; print JSON::PP->new->canonical->encode(inventory($ARGV[1]));',str(HERE/"inventory_bliss_processes.pl"),str(proc)])
            report=validate(json.loads(raw))
            self.assertEqual(len(report["mixers"]),2)
            self.assertEqual(report["mixers"][0]["weights"]["values"],[1]*23)
            self.assertEqual(report["mixers"][0]["executable"]["elf_machine"],"aarch64")
            self.assertEqual(report["mixers"][0]["matrix_argument"],"present")
            self.assertEqual(report["mixers"][1]["weights"],{"state":"unparsed","values":None})
            self.assertEqual(report["preferences"]["values"],{"weight_tempo":4,"weight_chroma":57,"use_forest":1})
            for forbidden in (b"SECRET",b"PRIVATE",b"/secret",b"/private",str(root).encode()):
                self.assertNotIn(forbidden,raw)
            report["mixers"][0]["extra"]="secret"
            with self.assertRaises(ValueError):
                validate(report)
    def test_source_layout_without_explicit_prefsdir(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            (root/"slimserver.pl").write_text("# not executed")
            (root/"prefs/plugin").mkdir(parents=True)
            (root/"prefs/server.prefs").write_text("password: PRIVATE\n")
            (root/"prefs/plugin/blissmixer.prefs").write_text("weight_tempo: 7\nweight_chroma: 57\n")
            (root/"prefs/learned_matrix.json").write_text("PRIVATE_MATRIX")
            proc=root/"proc/10"
            proc.mkdir(parents=True)
            (proc/"comm").write_text("perl\n")
            (proc/"cmdline").write_bytes(b"perl\0"+str(root/"slimserver.pl").encode()+b"\0")
            def observe():
                raw=subprocess.check_output(["perl","-e",'require $ARGV[0]; print JSON::PP->new->canonical->encode(inventory($ARGV[1]));',str(HERE/"inventory_bliss_processes.pl"),str(proc.parent)])
                self.assertNotIn(str(root).encode(),raw)
                self.assertNotIn(b"PRIVATE",raw)
                return validate(json.loads(raw))["preferences"]
            p=observe()
            self.assertEqual(p["discovery_method"],"unix_source_layout_candidate")
            self.assertEqual(p["values"],{"weight_tempo":7,"weight_chroma":57})
            self.assertTrue(p["server_prefs_present"])
            self.assertTrue(p["matrix_file_candidates"]["learned_matrix"])
            # An ambiguous explicit argument must not silently fall back.
            (proc/"cmdline").write_bytes(b"perl\0"+str(root/"slimserver.pl").encode()+b"\0--prefsdir\0")
            p=observe()
            self.assertEqual(p["discovery_method"],"ambiguous_argument")
            self.assertEqual(p["values"],{})

    def test_absence_and_duplicates(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            raw=subprocess.check_output(["perl","-e",'require $ARGV[0]; print JSON::PP->new->canonical->encode(inventory($ARGV[1]));',str(HERE/"inventory_bliss_processes.pl"),str(root)])
            d=validate(json.loads(raw))
            self.assertEqual(d["mixers"],[])
            self.assertEqual(d["preferences"]["state"],"not_discovered")
            v=subprocess.check_output(["perl","-e",'require $ARGV[0]; print JSON::PP->new->encode(weights(["m","--weights","1","-w","2"]));',str(HERE/"inventory_bliss_processes.pl")])
            self.assertEqual(json.loads(v),{"state":"unparsed","values":None})

if __name__=="__main__":
    unittest.main()
