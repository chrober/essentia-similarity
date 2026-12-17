import hashlib
import json
from pathlib import Path
import re

root=Path(__file__).resolve().parent
data=root/"data"
p=(data/"experimental-bliss-coordinate-profile.json").read_bytes()
e=json.loads((data/"nq-01-native-ci.json").read_bytes())
assert hashlib.sha1(b"blob "+str(len(p)).encode()+b"\0"+p).hexdigest()==e["profile_git_blob"]
assert e["status"]=="PASS" and e["run_id"]==49866089482 and len(e["jobs"])==2
assert e["source_revision"]=="974a6576bc52985cc4a4083881f371a6585ef58d"
pattern=r"NATIVE_PROFILE (\w+) eligible=(\d+) strict_top_k=(\d+) ambiguous_top_k=(\d+) distances=(\d+) max_ideal_abs=([\d.e+-]+) max_rounded_abs=([\d.e+-]+) max_ideal_scaled=([\d.e+-]+)$"
rows=[]
for j in e["jobs"]:
    assert j["conclusion"]=="success" and len(j["log_lines"])==5
    current=[]
    for line in j["log_lines"][:4]:
        m=re.search(pattern,line)
        assert m
        name,eligible,strict,ambiguous,distances,a,b,c=m.groups()
        assert int(eligible)==497 and int(strict)+int(ambiguous)==216 and int(distances)==5760
        assert all(0<=float(v)<1 for v in (a,b,c)) and float(c)<=e["scaled_error_tolerance"]
        current.append(m.groups())
    assert [r[0] for r in current]==["default","raw","max_normalized","restored_default"]
    assert current[0][1:]==current[3][1:]
    assert "test result: ok. 1 passed; 0 failed;" in j["log_lines"][4]
    rows.append(current)
assert rows[0]==rows[1]
print("NQ-01 archived native CI evidence: PASS (2 OS, 46080 distances, 1728 top-K checks)")
