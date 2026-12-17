#!/usr/bin/env python3
"""DS-06A: exact private playlist mapping and guarded LMS read-only preflight."""
import argparse
from contextlib import closing
import http.client
import ipaddress
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import urlsplit
from benchmark_independent_engines import require,readonly
from bliss_essentia_label_association import guarded_path,stamp
from evaluate_external_human_quality import read_bound,ARCHIVE
from evaluate_full_library_baselines import load_manifest
from evaluate_native_playlists import check_report,check_playlists,REPORT_SHA
from run_native_dstm import sha,private_write
from run_hybrid_dstm import METHODS,DS04_SHA

DS03_SHA="e884680408ad391b80a450729c68d2f8f01da6a7c5485e5adf3f211f90402886"
PLAYER_RE=re.compile(r"[A-Za-z0-9:_.-]{1,128}")
CAP=512*1024

def playlists(native,hybrid,manifest):
    r=read_bound(ARCHIVE/"ds-03a-hybrid.json",DS03_SHA)
    d=read_bound(ARCHIVE/"ds-04a-diagnostics.json",DS04_SHA)
    n=read_bound(ARCHIVE/"ds-02b-native.json",REPORT_SHA)
    check_report(n)
    require(r["ds04a_sha256"]==DS04_SHA and r["native_report_sha256"]==REPORT_SHA
            and r["native_private_playlist_sha256"]==d["private_playlist_sha256"]
            and r["complete_arms"]==list(METHODS),"report_binding")
    s,parts=load_manifest(ARCHIVE/"flr-02.json",manifest)
    require(r["snapshot_digests"]==d["snapshot_digests"]
            and r["private_manifest_sha256"]==s["private_manifest_sha256"],"snapshot_binding")
    h=read_bound(hybrid,r["private_playlist_sha256"])
    require(set(h)=={"schema","scope","seeds","arms","ds04a_sha256","native_private_playlist_sha256","snapshot_digests"}
            and h["schema"]=="ds03a-private-playlists-v1" and h["scope"]=="known_validation"
            and h["ds04a_sha256"]==DS04_SHA and h["native_private_playlist_sha256"]==d["private_playlist_sha256"]
            and h["snapshot_digests"]==r["snapshot_digests"] and set(h["arms"])==set(METHODS),"hybrid_binding")
    eligible={k for k,_ in parts["validation"]}
    seeds=h["seeds"]
    require(isinstance(seeds,list) and len(seeds)==3 and len(set(seeds))==3 and set(seeds)<=eligible,"seed_contract")
    old=check_playlists(read_bound(native,d["private_playlist_sha256"]),n,seeds,eligible)
    out={"native_"+k:q for k,q in old.items()}
    for k in METHODS:
        q=h["arms"][k]
        require(isinstance(q,list) and len(q)==50 and len(set(q))==50 and set(q)<=eligible and q[:3]==seeds,"hybrid_membership")
        out[k]=q
    return s,out

def local_url(u):
    if not isinstance(u,str) or len(u)>16384 or any(ord(c)<32 for c in u):
        return False
    p=urlsplit(u)
    return p.scheme=="file" and not p.netloc and p.path.startswith("/") and not p.query and not p.fragment

def map_keys(keys,identity,library):
    rows={}
    ids=set();urls=set()
    for k in sorted(keys):
        hit=identity.execute("SELECT lms_track_id,lms_urlmd5,recording_mbid FROM track_identity WHERE database_file=? COLLATE BINARY",(k,)).fetchmany(2)
        require(len(hit)==1,"identity_key_not_unique")
        tid,md5,rec=hit[0]
        require(type(tid) is int and tid>0 and isinstance(md5,str) and re.fullmatch("[0-9a-fA-F]{32}",md5),"identity_invalid")
        hit=library.execute("SELECT id,url,urlmd5,musicbrainz_id,remote,audio FROM tracks WHERE id=?",(tid,)).fetchmany(2)
        require(len(hit)==1,"library_track_not_unique")
        lid,url,lmd5,lrec,remote,audio=hit[0]
        require(lid==tid and lmd5==md5 and (rec is None or rec==lrec)
                and remote==0 and audio==1 and local_url(url),"library_identity_mismatch")
        require(tid not in ids and url not in urls,"noninjective_mapping")
        ids.add(tid);urls.add(url)
        rows[k]={"id":tid,"url":url}
    return rows

def endpoint(server):
    u=urlsplit(server)
    ip=ipaddress.ip_address(u.hostname or "")
    require(u.scheme=="http" and ip.version==4 and any(ip in ipaddress.ip_network(n)
        for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","127.0.0.0/8"))
        and u.port is not None and u.username is None and u.password is None
        and u.path in ("","/") and not u.query and not u.fragment,"explicit_private_http_endpoint")
    return str(ip),u.port

def number(v):
    require(type(v) is int or isinstance(v,str) and re.fullmatch("[0-9]+",v),"numeric_field")
    return int(v)

class Client:
    def __init__(self,server):
        self.host,self.port=endpoint(server)
        self.counter=0

    def query(self,player,cmd):
        # Only read operations; no generic command arguments.
        require(isinstance(player,str) and (not player or PLAYER_RE.fullmatch(player)),"player_id")
        valid=(not player and (cmd==["version","?"] or cmd==["players",0,100]
               or cmd==["pref","maxPlaylistLength","?"]
               or (len(cmd)==5 and cmd[:3]==["titles",0,1] and re.fullmatch(r"track_id:[1-9][0-9]*",cmd[3]) and cmd[4]=="tags:u")))
        valid=valid or bool(player and cmd in (["status",0,1,"tags:u"],["sync","?"],["playerpref","plugin.dontstopthemusic:provider","?"]))
        require(valid,"query_not_allowlisted")
        self.counter+=1
        body=json.dumps({"id":self.counter,"method":"slim.request","params":[player,cmd]},ensure_ascii=True).encode("ascii")
        c=http.client.HTTPConnection(self.host,self.port,timeout=8)
        try:
            c.request("POST","/jsonrpc.js",body=body,headers={"Content-Type":"application/json"})
            res=c.getresponse()
            raw=res.read(CAP+1)
            require(res.status==200 and len(raw)<=CAP,"rpc_http_response")
        finally:
            c.close()
        d=json.loads(raw)
        require(isinstance(d,dict) and d.get("id")==self.counter and d.get("error") is None
                and isinstance(d.get("result"),dict) and not d["result"].get("error"),"rpc_response")
        return d["result"]

def players(c):
    r=c.query("",["players",0,100])
    n=number(r["count"])
    a=r.get("players_loop",[])
    require(n<=100 and isinstance(a,list) and len(a)==n,"player_inventory")
    out={}
    for v in a:
        k=v["playerid"]
        require(isinstance(k,str) and PLAYER_RE.fullmatch(k) and k not in out
                and isinstance(v["name"],str),"player_identity")
        out[k]={"name":v["name"],"connected":number(v["connected"])==1,"isplayer":number(v["isplayer"])==1}
    return out

def player_state(c,p):
    s=c.query(p,["status",0,1,"tags:u"])
    sync=c.query(p,["sync","?"]).get("_sync")
    provider=c.query(p,["playerpref","plugin.dontstopthemusic:provider","?"]).get("_p2")
    limit=number(c.query("",["pref","maxPlaylistLength","?"])["_p2"])
    state={"connected":number(s["player_connected"])==1,"powered":number(s.get("power",0))==1,
        "mode":s["mode"],"queue_tracks":number(s["playlist_tracks"]),
        "shuffle":number(s["playlist shuffle"]),"repeat":number(s["playlist repeat"]),
        "unsynced":sync=="-" and not s.get("sync_master") and not s.get("sync_slaves"),
        "dstm_disabled":provider in ("",0,"0",False) and provider is not None,
        "dstm_preference_observed":provider is not None,
        "library_restriction":bool(s.get("library_id")),"scan_active":bool(s.get("rescan")),
        "playlist_limit":limit}
    require(state["mode"] in ("play","pause","stop"),"unknown_player_mode")
    reasons=[k for k,v in (("not_connected",not state["connected"]),("not_powered",not state["powered"]),
        ("synced_or_unknown",not state["unsynced"]),("shuffle_enabled",state["shuffle"]!=0),
        ("repeat_enabled",state["repeat"]!=0),("dstm_enabled_or_unknown",not state["dstm_disabled"]),
        ("restricted_library",state["library_restriction"]),("scan_active",state["scan_active"]),
        ("playlist_limit",0<limit<50)) if v]
    return state,reasons

def verify_live(c,queue):
    counts={"verified":0,"missing_or_changed":0}
    for t in queue:
        r=c.query("",["titles",0,1,"track_id:"+str(t["id"]),"tags:u"])
        require(not r.get("rescan"),"scan_active")
        rows=r.get("titles_loop",[])
        if number(r["count"])==1 and len(rows)==1 and number(rows[0]["id"])==t["id"] and rows[0].get("url")==t["url"]:
            counts["verified"]+=1
        else:
            counts["missing_or_changed"]+=1
    return counts

def run(a):
    s,qs=playlists(a.native_playlists,a.hybrid_playlists,a.private_manifest)
    paths=[guarded_path(p) for p in (a.identity_db,a.library_db)]
    require(not paths[0].samefile(paths[1]),"distinct_sources")
    before=[stamp(p) for p in paths]
    expected=[s["snapshot_digests"][k] for k in ("identity","library")]
    require([sha(p) for p in paths]==expected,"identity_library_digest")
    keys={k for q in qs.values() for k in q}
    with closing(readonly(paths[0])) as i,closing(readonly(paths[1])) as l:
        mapped=map_keys(keys,i,l)
    require(all(stamp(p)==t and sha(p)==h and stamp(p)==t for p,t,h in zip(paths,before,expected)),"source_changed")
    c=Client(a.server)
    v=c.query("",["version","?"]).get("_version")
    require(isinstance(v,str) and re.fullmatch(r"[0-9][A-Za-z0-9.+_-]{0,79}",v),"server_version")
    ps=players(c)
    report={"schema":"ds06a-playback-preflight-v1","status":"OBSERVED","ds03a_sha256":DS03_SHA,
        "playlist_count":len(qs),"unique_mapped_tracks":len(mapped),"all_snapshot_mappings_exact":True,
        "server_version":v,"player_count":len(ps),"connected_players":sum(p["connected"] and p["isplayer"] for p in ps.values()),
        "live_selected_playlist":None,"selected_player_state":None,"blockers":[],
        "read_only_rpc":True,"mutation_commands_sent":False,"audio_opened":False,"source_bytes_unchanged":True}
    # These details are for the local terminal only, not the aggregate output.
    print("Available players (local only; do not upload):")
    for k,p in ps.items():
        print(json.dumps({"player":k,**p},ensure_ascii=True))
    print("Available playlist variants:",", ".join(qs))
    if a.player is not None:
        require(a.player in ps and ps[a.player]["isplayer"] and a.arm in qs,"explicit_player_and_arm")
        state,blockers=player_state(c,a.player)
        report["selected_player_state"]=state
        report["blockers"]=blockers
        counts=verify_live(c,[mapped[k] for k in qs[a.arm]])
        report["live_selected_playlist"]={"arm":a.arm,"tracks":50,**counts}
        if counts["verified"]!=50:
            report["blockers"].append("live_track_mapping_mismatch")
        state2,blockers2=player_state(c,a.player)
        if state2!=state:
            report["blockers"].append("player_state_changed")
        report["blockers"]=sorted(set(report["blockers"]+blockers2))
    report["rpc_requests"]=c.counter
    require(all(stamp(p)==t and sha(p)==h and stamp(p)==t for p,t,h in zip(paths,before,expected)),"source_changed")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("native-playlists","hybrid-playlists","private-manifest","identity-db","library-db","output"):
        p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--server",required=True)
    p.add_argument("--player")
    p.add_argument("--arm")
    p.add_argument("--read-only-opt-in",action="store_true")
    a=p.parse_args()
    require(a.read_only_opt_in and (a.player is None)==(a.arm is None)
            and not a.output.exists() and not a.output.is_symlink(),"read_only_opt_in_new_output")
    r=run(a)
    private_write(a.output,r)
    print("DS-06A: snapshot mappings",r["unique_mapped_tracks"],"playlists",r["playlist_count"])
    if r["live_selected_playlist"] is not None:
        print("Live mapping verified:",r["live_selected_playlist"]["verified"],"/50")
        print("Blockers:",r["blockers"])
    print("No player changes sent.")

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,http.client.HTTPException) as e:
        raise SystemExit("DS-06A refused ("+type(e).__name__+"); inspect local inputs") from None
