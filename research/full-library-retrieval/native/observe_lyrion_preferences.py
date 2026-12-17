#!/usr/bin/env python3
"""NQ-02C: explicitly allowlisted, read-only Lyrion JSON-RPC queries."""
import argparse
import ipaddress
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from urllib.error import HTTPError, URLError

KEYS=("weight_tempo","weight_timbre","weight_loudness","weight_chroma",
      "use_adaptive_weights","use_forest","num_seed_tracks","seed_strict_order")
GROUPS=KEYS[:4]
DEFAULTS=(4,30,9,57)
SIZES=(1,7,2,13)

class Refuse(ValueError):
    pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise Refuse("redirect_refused")

def endpoint(server):
    u=urlsplit(server)
    try:
        ip=ipaddress.ip_address(u.hostname or "")
        port=u.port
    except ValueError:
        raise Refuse("explicit_private_ip_and_port_required") from None
    if (u.scheme!="http" or ip.version!=4 or not any(ip in ipaddress.ip_network(n)
        for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","127.0.0.0/8"))
        or port is None or u.username is not None or u.password is not None
        or u.path not in ("","/") or u.query or u.fragment):
        raise Refuse("explicit_private_http_ip_and_port_required")
    return f"http://{ip}:{port}/jsonrpc.js"

class Client:
    def __init__(self,server):
        self.url=endpoint(server)
        self.opener=build_opener(ProxyHandler({}),NoRedirect())
        self.counter=0

    def query(self,command,field):
        # No externally supplied command text. Refuse all mutations.
        if command==["version","?"]:
            expected="_version"
        elif (len(command)==3 and command[0]=="pref" and command[2]=="?"
              and command[1] in {"plugin.blissmixer:"+k for k in KEYS}):
            expected="_p2"
        else:
            raise Refuse("command_not_allowlisted")
        if field!=expected:
            raise Refuse("unexpected_result_field")
        self.counter+=1
        payload={"id":self.counter,"method":"slim.request","params":["",command]}
        req=Request(self.url,data=json.dumps(payload).encode("ascii"),
                    headers={"Content-Type":"application/json"},method="POST")
        with self.opener.open(req,timeout=5) as response:
            if response.status!=200:
                raise Refuse("unexpected_http_status")
            raw=response.read(32769)
        if len(raw)>32768:
            raise Refuse("response_too_large")
        d=json.loads(raw)
        if (not isinstance(d,dict) or d.get("id")!=self.counter
                or d.get("error") is not None or not isinstance(d.get("result"),dict)):
            raise Refuse("invalid_rpc_response")
        return d["result"].get(field)

def scalar(v):
    if type(v) is int and 0<=v<=999999:
        return v
    if isinstance(v,str) and re.fullmatch(r"[0-9]{1,6}",v):
        return int(v)
    return None

def version(c):
    v=c.query(["version","?"],"_version")
    if not isinstance(v,str) or not re.fullmatch(r"[0-9][A-Za-z0-9.+_-]{0,79}",v):
        raise Refuse("unrecognized_server_version")
    return v

def snapshot(c):
    return {k:scalar(c.query(["pref","plugin.blissmixer:"+k,"?"],"_p2")) for k in KEYS}

def derive(p):
    # Source projection only, not a claim about the deployed plugin revision.
    v=[p[k] for k in GROUPS]
    if any(x is None or x<=0 for x in v):
        return None
    total=sum(v)
    return [100*x/(total*d) for x,d,n in zip(v,DEFAULTS,SIZES) for _ in range(n)]

def observe(c):
    v=version(c)
    first=snapshot(c)
    second=snapshot(c)
    if first!=second or version(c)!=v:
        raise Refuse("preference_snapshot_changed")
    weights=derive(first)
    return {"schema":"nq02c-lyrion-preferences-v1","status":"OBSERVED",
            "lyrion_version":v,"scope":"allowlisted_read_only_jsonrpc_queries",
            "preferences":first,"two_consecutive_snapshots_agree":True,
            "source_projection_coordinate_multipliers":weights,
            "source_projection_unit_weights":None if weights is None else all(abs(x-1)<1e-12 for x in weights),
            "source_projection_revision":"c8f4b5556e52f7099f56eedd053e765a9adea7ff",
            "running_mixer_verified":False,"installed_plugin_revision_verified":False,
            "effective_request_metric_verified":False,"matrix_state_verified":False,
            "mutation_commands_sent":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--server",required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if a.output.exists() or a.output.is_symlink():
        p.error("output must be new")
    try:
        report=observe(Client(a.server))
        with a.output.open("x",encoding="utf-8",newline="\n") as f:
            json.dump(report,f,indent=2,allow_nan=False)
            f.write("\n")
        print("NQ-02C report:",a.output)
    except HTTPError as e:
        raise SystemExit(f"NQ-02C refused: HTTP {e.code}; verify local Lyrion address and access.") from None
    except (OSError,URLError,ValueError,TypeError):
        raise SystemExit("NQ-02C refused: endpoint, transport or response could not be verified; no further probing.") from None

if __name__=="__main__":
    main()
