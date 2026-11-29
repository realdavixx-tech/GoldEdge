"""Continuous-state checkpoint prototype; synthetic qualification only."""
import csv
import gzip
import hashlib
import json
import multiprocessing as mp
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from datetime import date,timedelta
from pathlib import Path
from . import ledger
from .execution import Quote,check
from .hyp004_core import ARMS,SCENARIOS
from .hyp004_runner import BreakoutRun,replay_day
from .fast_breakout import FastBreakoutRun,FastMatchedBreakout
from .discovery_replay import bounds
from .recovery_checkpoint import encode,digest,save_checkpoint,load_checkpoint

DYNAMIC=("last_ts","entry","exit","exit_request","reason","expired","last_mark","trough","events")


def pack(runs):
    out={}
    for k,r in runs.items():
        active=None
        if r.active is not None:
            m=r.active
            active={"row":r.active_row,"last_ts":m.last_ts,"long_gap":m.long_gap,
                    "arms":{a:{f:getattr(v,f) for f in DYNAMIC} for a,v in m.replays.items()}}
        out[k]={"paths":{a:vars(p) for a,p in r.paths.items()},
                "records":r.records,"issues":r.issues,"counts":dict(r.counts),"active":active}
    return json.loads(encode(out))


def restore(state):
    check(set(state)==set(SCENARIOS),"Scenario mismatch")
    runs={k:FastBreakoutRun(v) for k,v in SCENARIOS.items()}
    for k,r in runs.items():
        s=state[k]
        check(set(s["paths"])==set(r.paths),"Account arms mismatch")
        for a,p in r.paths.items():
            check(set(s["paths"][a])==set(vars(p)),"Account fields mismatch")
            vars(p).update(s["paths"][a])
        r.records=s["records"]
        r.issues=s["issues"]
        r.counts=Counter(s["counts"])
        if s["active"] is not None:
            v=s["active"]
            row=v["row"]
            row["directions"]={a:row["directions"][a] for a in ARMS}
            m=FastMatchedBreakout(row,r.scenario)
            m.last_ts=v["last_ts"]
            m.long_gap=v["long_gap"]
            seen={}
            for a,arm in m.replays.items():
                fields=v["arms"][a]
                check(set(fields)==set(DYNAMIC),"Replay fields mismatch")
                if id(arm) in seen:
                    check(seen[id(arm)]==fields,"Shared state mismatch")
                seen[id(arm)]=fields
                for f,value in fields.items():
                    setattr(arm,f,tuple(value) if f in ("entry","exit") and value is not None else value)
            r.active=m
            r.active_row=row
    return runs


def paths(root,index):
    return {k:root/f"{index:06d}-{k}.csv.gz" for k in SCENARIOS}


def segment(root,index,identity,state,items,crash=False):
    """Child commits closed gzip streams before atomic checkpoint."""
    root=Path(root)
    runs=restore(state)
    artifacts=paths(root,index)
    with ExitStack() as stack:
        for k,r in runs.items():
            f=stack.enter_context(gzip.open(artifacts[k],"wt",encoding="utf-8",newline="",compresslevel=1))
            r.mark_writer=csv.writer(f)
        for item in items:
            d=date.fromisoformat(item["date"])
            row=item["row"]
            if row and row["reason"]=="signal":
                row["directions"]={a:row["directions"][a] for a in ARMS}
            replay_day(d,[Quote(*q) for q in item["quotes"]],row,runs)
        if crash:
            os._exit(87)
    for p in artifacts.values():
        with p.open("r+b") as f:
            os.fsync(f.fileno())
    save_checkpoint(root/f"{index:06d}.json",identity,index,pack(runs),artifacts)
    return index


def continuous(items,root,chunk_days=3,crash_index=None):
    """Single-controller synthetic runner. Explicit restart verifies chain.
    Sequential state dependencies; separate process per chunk.
    """
    check(type(chunk_days) is int and 1<=chunk_days<=28,"Invalid chunk size")
    check(bool(items),"Empty workload")
    days=[date.fromisoformat(x["date"]) for x in items]
    check(all(b==a+timedelta(days=1) for a,b in zip(days,days[1:])),"Nonconsecutive calendar")
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    identity={"purpose":"synthetic_continuous","code":ledger.code_hash(),
              "dataset":hashlib.sha256(encode(items)).hexdigest(),"chunk_days":chunk_days}
    state=pack({k:FastBreakoutRun(v) for k,v in SCENARIOS.items()})
    previous=None
    reused=0
    count=0
    missing=False
    for i,start in enumerate(range(0,len(items),chunk_days)):
        key={**identity,"previous":previous}
        path=root/f"{i:06d}.json"
        if path.exists():
            check(not missing,"Checkpoint chain has a gap")
            reused+=1
        else:
            missing=True
            with ProcessPoolExecutor(max_workers=1,mp_context=mp.get_context("spawn")) as pool:
                check(pool.submit(segment,root,i,key,state,items[start:start+chunk_days],
                                  i==crash_index).result()==i,"Worker index mismatch")
        payload=load_checkpoint(path,key,paths(root,i))
        check(payload["index"]==i,"Checkpoint index mismatch")
        state=payload["state"]
        previous=digest(path)
        count+=1
    runs=restore(state)
    for r in runs.values():
        r.terminal(bounds(days[-1])[1]-1)
    hashes={}
    import io
    for k in runs:
        h=hashlib.sha256()
        buf=io.StringIO(newline="")
        csv.writer(buf).writerow(["quote_ms","decision_ms",*ARMS])
        h.update(buf.getvalue().encode("utf-8"))
        for i in range(count):
            with gzip.open(paths(root,i)[k],"rb") as f:
                for block in iter(lambda:f.read(1024*1024),b""):
                    h.update(block)
        hashes[k]=h.hexdigest()
    return {"state":pack(runs),"marks":hashes,"reused":reused,"chunks":count}
