"""DS-02A: synchronous, offline queue simulation kernel and native request contract.

No network, SQLite, audio, player, plugin or file access. Candidate backends
are explicit callables. Controlled strict-tail mode only; not live DSTM parity.
"""
from dataclasses import dataclass
from typing import Callable
import math

MAX_TRACKS=10000
MAX_KEY_BYTES=4096

def require(ok,reason):
    if not ok:
        raise ValueError(reason)

def integer(v,lo,hi):
    return type(v) is int and lo<=v<=hi

def key_ok(v):
    return isinstance(v,str) and 0<len(v.encode("utf-8"))<=MAX_KEY_BYTES and not any(c in v for c in "\x00\r\n")

@dataclass(frozen=True)
class Policy:
    seed_count:int=3
    previous_count:int=100
    refill_threshold:int=2
    batch_size:int=5
    target_tracks:int=50
    no_repeat_artist:int=0
    no_repeat_album:int=0
    adaptive:bool=False
    learned_percent:int=0

    def __post_init__(self):
        require(integer(self.seed_count,1,100) and integer(self.previous_count,0,MAX_TRACKS)
                and integer(self.refill_threshold,1,100) and integer(self.batch_size,1,50)
                and integer(self.target_tracks,1,MAX_TRACKS)
                and integer(self.no_repeat_artist,0,65535) and integer(self.no_repeat_album,0,65535)
                and self.previous_count>=max(self.no_repeat_artist,self.no_repeat_album)
                and type(self.adaptive) is bool and integer(self.learned_percent,0,100)
                and (self.adaptive or self.learned_percent==0),"invalid_policy")

@dataclass(frozen=True)
class Request:
    seeds:tuple
    previous:tuple
    count:int
    policy:Policy

    def native_payload(self):
        # Restricted experimental profile, not all deployed Lab settings.
        # No optional file paths, provider settings, random or upload operations.
        return {"count":self.count,"tracks":list(self.seeds),"previous":list(self.previous),
                "shuffle":0,"filtergenre":0,"filterxmas":0,"min":0,"max":0,
                "maxbpmdiff":0,"norepart":self.policy.no_repeat_artist,
                "norepalb":self.policy.no_repeat_album,"genregroups":[],"allgenres":0,
                "forest":0,"adaptiveweights":int(self.policy.adaptive),
                "learnedblend":self.policy.learned_percent,"debug":1,"json":1,
                "artist_repeat_mode":"exact_bliss_credit"}

def native_response(value,count):
    """Validate native JSON list of TrackFile entries; no sorting or dedup here."""
    require(isinstance(value,list) and len(value)<=count,"invalid_native_count")
    keys=[]
    for row in value:
        require(isinstance(row,dict) and set(row)=={"file","sim"} and key_ok(row["file"])
                and type(row["sim"]) in (int,float) and math.isfinite(row["sim"])
                and row["sim"]>=0,"invalid_native_track")
        keys.append(row["file"])
    return tuple(keys)

@dataclass(frozen=True)
class Refill:
    play_index:int
    remaining_before:int
    seeds:tuple
    previous:tuple
    returned_count:int
    duplicate_count:int
    appended:tuple

@dataclass(frozen=True)
class Result:
    playlist:tuple
    refills:tuple
    status:str
    virtual_play_index:int

def simulate(initial,eligible,policy:Policy,backend:Callable[[Request],tuple]):
    """Generate a finite queue prefix. All seed/candidate keys prequalified.

    Index is virtual streaming position (starts at 0). Append at the same
    strict remaining<threshold condition as DSTM. One refill per position;
    no repeat of failed requests, no live fallback, no queue pruning.
    Last request uses the full configured batch; only its append is clipped
    to the experiment horizon. All generated entries are kept in queue.
    """
    require(isinstance(initial,(tuple,list)) and 0<len(initial)<=policy.target_tracks
            and all(key_ok(k) for k in initial) and len(set(initial))==len(initial),"invalid_initial_queue")
    require(isinstance(eligible,(set,frozenset)) and set(initial)<=eligible,"initial_outside_catalogue")
    queue=list(initial)
    seen=set(queue)
    events=[]
    i=0
    while len(queue)<policy.target_tracks:
        require(0<=i<len(queue),"virtual_queue_exhausted")
        remaining=len(queue)-i-1
        if remaining<policy.refill_threshold:
            seeds=tuple(reversed(queue[-policy.seed_count:]))
            previous=tuple(reversed(queue[-policy.previous_count:])) if policy.previous_count else ()
            req=Request(seeds,previous,policy.batch_size,policy)
            returned=backend(req)
            require(isinstance(returned,(tuple,list)) and len(returned)<=req.count
                    and all(key_ok(k) for k in returned),"invalid_backend_response")
            require(all(k in eligible for k in returned),"candidate_outside_catalogue")
            appended=[]
            duplicates=0
            for k in returned:
                if k in seen:
                    duplicates+=1
                else:
                    # Count all duplicate occurrences, including in the terminal batch.
                    seen.add(k)
                    appended.append(k)
            kept=tuple(appended[:policy.target_tracks-len(queue)])
            events.append(Refill(i,remaining,seeds,previous,len(returned),duplicates,kept))
            if not kept:
                return Result(tuple(queue),tuple(events),"NO_NEW_CANDIDATES",i)
            queue.extend(kept)
            if len(queue)==policy.target_tracks:
                break
        i+=1
    return Result(tuple(queue),tuple(events),"TARGET_REACHED",i)

def aggregate(result):
    """Nonidentifying operational counters, no keys or individual distances."""
    return {"status":result.status,"playlist_tracks":len(result.playlist),
            "refill_requests":len(result.refills),
            "returned_candidates":sum(r.returned_count for r in result.refills),
            "discarded_duplicates":sum(r.duplicate_count for r in result.refills),
            "appended_tracks":sum(len(r.appended) for r in result.refills),
            "virtual_play_index":result.virtual_play_index,
            "seed_counts":[len(r.seeds) for r in result.refills],
            "remaining_before_refill":[r.remaining_before for r in result.refills],
            "live_dstm_parity_verified":False,"audio_opened":False,
            "player_commands_sent":False}
