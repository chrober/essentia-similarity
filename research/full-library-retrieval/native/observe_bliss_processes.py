#!/usr/bin/env python3
"""Read-only NQ-02 over the user's existing authenticated SSH connection."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import math

KINDS={"bliss-mixer","bliss-mixer-lab"}
PREFS={"weight_tempo","weight_timbre","weight_loudness","weight_chroma","use_forest",
       "use_adaptive_weights","num_seed_tracks","seed_strict_order"}

def validate(d):
    def check(v):
        if not v:
            raise ValueError("unexpected inventory schema")
    check(set(d)=={"schema","status","remote_mutations_performed","audio_or_library_db_opened",
                  "scope","mixers","matching_lyrion_processes","unreadable_or_changed_processes","preferences"})
    check(d["schema"]=="nq02-bliss-process-inventory-v2" and d["status"]=="OBSERVED"
          and d["remote_mutations_performed"] is False and d["audio_or_library_db_opened"] is False
          and d["scope"]=="proc_and_allowlisted_preferences_only")
    for n in ("matching_lyrion_processes","unreadable_or_changed_processes"):
        check(type(d[n]) is int and 0<=d[n]<=100000)
    check(isinstance(d["mixers"],list) and len(d["mixers"])<=64)
    for m in d["mixers"]:
        check(set(m)=={"kind","executable","weights","matrix_argument"} and m["kind"] in KINDS)
        e=m["executable"]
        if e["state"]=="hashed":
            check(set(e)=={"state","sha256","elf_machine"} and bool(re.fullmatch("[0-9a-f]{64}",e["sha256"]))
                  and e["elf_machine"] in {"arm","aarch64","x86","x86_64","unknown"})
        else:
            check(e=={"state":"unreadable"})
        w=m["weights"]
        check(set(w)=={"state","values"})
        if w["state"]=="explicit":
            check(isinstance(w["values"],list) and len(w["values"])==23
                  and all(type(v) in (float,int) and math.isfinite(v) and abs(v)<=1e6 for v in w["values"]))
        else:
            check(w["state"] in {"absent","unparsed"} and w["values"] is None)
        check(m["matrix_argument"] in {"absent","present","ambiguous"})
    p=d["preferences"]
    check(set(p)=={"state","values","discovery_method","server_prefs_present","matrix_file_candidates"} and p["state"] in {"not_discovered","not_readable","observed_allowlisted_scalars"})
    check(isinstance(p["values"],dict) and set(p["values"])<=PREFS
          and all(type(v) is int and 0<=v<=999999 for v in p["values"].values()))
    check(p["state"]=="observed_allowlisted_scalars" or not p["values"])
    check(p["discovery_method"] in {"explicit_argument","unix_source_layout_candidate","ambiguous_argument","unresolved"})
    check(type(p["server_prefs_present"]) is bool)
    check(set(p["matrix_file_candidates"])=={"learned_matrix","legacy_lab_matrix"}
          and all(type(v) is bool for v in p["matrix_file_candidates"].values()))
    return d

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target",required=True)
    p.add_argument("--expected-hostname",required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+@[A-Za-z0-9.-]+",a.target) or a.target.startswith("-"):
        p.error("expected a safe user@host")
    if not re.fullmatch(r"[A-Za-z0-9.-]{1,80}",a.expected_hostname) or a.expected_hostname.startswith("-"):
        p.error("invalid expected hostname")
    if a.output.exists() or a.output.is_symlink():
        p.error("output must be new")
    script=Path(__file__).with_name("inventory_bliss_processes.pl").read_bytes()
    # Read source from stdin, no remote script or temporary file created.
    # Force LF in case the checkout uses Windows CRLF.
    try:
        proc=subprocess.run(["ssh","-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes",
                            "-o","ConnectTimeout=8",a.target,"perl","-",a.expected_hostname],
                            input=script.replace(b"\r\n",b"\n"),capture_output=True,timeout=90,check=False)
        if proc.returncode:
            raise SystemExit("NQ-02 SSH/Perl observation refused (check host identity, SSH access and Perl modules); no report written.")
        if len(proc.stdout)>65536:
            raise ValueError("unexpected output length")
        d=validate(json.loads(proc.stdout))
        with a.output.open("x",encoding="utf-8",newline="\n") as f:
            json.dump(d,f,indent=2,allow_nan=False)
            f.write("\n")
        print("NQ-02 observation saved:",a.output)
        print("Mixer processes:",len(d["mixers"]),"; preferences:",d["preferences"]["state"])
    except (OSError,ValueError,TypeError,KeyError,subprocess.TimeoutExpired):
        raise SystemExit("NQ-02 observation refused (transport or report validation failed); inspect locally.") from None

if __name__=="__main__":
    main()
