"""BOOK-010 frozen signal fixed-bracket exploratory replay.

Integer pipettes = USD per standard lot. Historical spread is in quotes,
fees are $5 round trip. No optimization, broker or reserved data.
"""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass, asdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from . import ledger
from .execution import check
from .price_action_discovery import encode, write_new
from .price_action_discovery_data import (
    INVENTORY_SHA256, QA_SHA256, EXPECTED_TICKS, load_day,
    verify_inventory, weekdays,
)
from .price_action_frequency import scan_day
from .price_action_range_frequency import scan, combine, ALL
from .price_action_session import SessionClock

PLAN_ID = "BOOK-010-BRACKET-001"
SOURCE = Path("local/research/BOOK-010/frequency-62f901d3-fc0a-47d9-918e-a678556000bb/frequency.json")
SOURCE_SHA = "ad98a73bbbdcc2104a795f6592524a62f2dd15760ce75f6ee6e8c45cbf419b00"
LABELS = dict(zip(ALL,(1065,209,795,18320,336,534,132)))
FEE = 5
TARGET = 100
STOP = 100
GAP = 60000
WINDOW = 5000


@dataclass(frozen=True)
class Cost:
    name:str
    slip:int
    latency:int
    stop_latency:int


COSTS=(Cost("reference",1,100,50),Cost("conservative",3,250,100),
       Cost("stress",5,500,250))


def first(mask):
    hits=np.flatnonzero(mask)
    return int(hits[0]) if len(hits) else None


class Day:
    def __init__(self,day,quotes):
        self.clock=SessionClock.london_discovery(day)
        self.ts=np.fromiter((q.ts for q in quotes),dtype=np.int64)
        self.bid=np.rint(np.array([q.bid for q in quotes])*100000).astype(np.int64)
        self.ask=np.rint(np.array([q.ask for q in quotes])*100000).astype(np.int64)
        self.ends=np.r_[np.flatnonzero(np.diff(self.ts)>GAP)+1,len(self.ts)]
        self.exit_index=self.at(self.clock.exit_ms)
        self.exit_ready=(self.exit_index<len(self.ts)
                         and self.ts[self.exit_index]-self.clock.exit_ms<=WINDOW)

    def at(self,ms):
        return int(np.searchsorted(self.ts,ms,side="left"))

    def end(self,i):
        return int(self.ends[np.searchsorted(self.ends,i,side="right")])

    def market(self,i,d,c):
        return int(self.ask[i] if d==1 else self.bid[i])+d*c.slip

    def audit_signal(self,e):
        t=e["ts"]
        check(type(t) is int and type(e["direction"]) is int
              and e["direction"] in (1,-1) and e["family"] in ALL,
              "Invalid signal identity")
        i=self.at(t)
        check(i<len(self.ts) and self.ts[i]==t
              and self.clock.entry_start_ms<=t<self.clock.entry_end_ms,
              "Signal timestamp missing or out of window")
        check(int(self.ask[i]-self.bid[i])==e["spread_pipettes"]
              and 0<=e["spread_pipettes"]<=10,"Signal spread mismatch")
        return i


def audit(day,quotes,source):
    """Reproduce every frozen label before permitting any outcome replay."""
    old=scan_day(day,quotes)
    new=scan(day,quotes)
    replayed=combine(old,new)
    check(encode(replayed)==encode(source),"Frozen signal replay mismatch")
    d=Day(day,quotes)
    counts=Counter()
    seen=set()
    last_bb={}
    for e in sorted(source["prior_signals"]+source["signals"],
                    key=lambda e:(e["ts"],e["family"],e["direction"])):
        d.audit_signal(e)
        key=(e["family"],e["ts"],e["direction"])
        check(key not in seen,"Duplicate family/direction/timestamp")
        seen.add(key)
        counts[e["family"]]+=1
        if e["family"]=="BB":
            k=(e["direction"],e["level_pips"])
            prev=last_bb.get(k)
            if prev is not None and e["ts"]-prev<300000:
                counts["BB_same_barrier_under_5min"]+=1
            last_bb[k]=e["ts"]
    return dict(counts)


def trade(day,i,d,c):
    """Pending entry, then one bracket, quote-side fills and gap censoring."""
    ts=day.ts
    end=day.end(i)
    ready=int(ts[i])+c.latency
    deadline=ready+WINDOW
    j=max(i+1,day.at(ready))
    if j>=end:
        if end<len(ts) and ts[end]<=deadline:
            return {"status":"censored_entry","decision_index":i},end
        if end<len(ts) and ts[end-1]<deadline:
            return {"status":"censored_entry","decision_index":i},end
        if end==len(ts) and ts[end-1]<deadline:
            return {"status":"censored_entry","decision_index":i},end
        return {"status":"expired","decision_index":i},max(i,day.at(deadline)-1)
    if ts[j]>deadline:
        return {"status":"expired","decision_index":i},day.at(deadline)-1
    entry=day.market(j,d,c)
    # Bid for long liquidation, ask for short. Target rests at
    # entry +/-100 pipettes; require one further pipette trade-through.
    side=day.bid if d==1 else day.ask
    movement=d*(side[j:end]-entry)
    target=first(movement>=TARGET+1)
    stop=first(movement<=-STOP)
    scheduled=day.at(day.clock.exit_ms+c.latency)
    options=[]
    if target is not None:
        options.append((j+target,0,"target"))
    if stop is not None:
        stop_i=j+stop
        fill=day.at(int(ts[stop_i])+c.stop_latency)
        if fill<end:
            options.append((fill,1,"stop"))
    if j<scheduled<end:
        options.append((scheduled,2,"session_exit"))
    options.sort()
    resolved=bool(options)
    k,_,reason=options[0] if resolved else (end-1,3,"gap_or_terminal")
    # Marks include both fees and hypothetical adverse market close;
    # after actual execution, use realized rather than hypothetical P&L.
    marks=(d*(side[j:k+1]-entry)-c.slip-FEE).astype(np.int64)
    pnl=None
    row={"decision_index":i,"entry_index":j,"entry_ms":int(ts[j]),
         "direction":d,"entry_price_pipettes":entry,
         "status":"closed" if resolved else "censored_position",
         "reason":reason,"last_observed_ms":int(ts[k])}
    if resolved:
        exit_price=entry+d*TARGET if reason=="target" else day.market(k,-d,c)
        pnl=d*(exit_price-entry)-FEE
        marks[-1]=pnl
        row.update(exit_index=k,exit_ms=int(ts[k]),exit_price_pipettes=exit_price,
                   net_usd=pnl,gross_usd=pnl+FEE,
                   matched_long_usd=day.market(k,-1,c)-day.market(j,1,c)-FEE,
                   matched_reverse_usd=(-d)*(day.market(k,d,c)-day.market(j,-d,c))-FEE)
    m=np.r_[0,marks]
    row.update(mark_low=int(m.min()),mark_high=int(m.max()),
               mark_drawdown=int((np.maximum.accumulate(m)-m).max()),
               late_session_exit=bool(resolved and reason=="session_exit"
                                      and ts[k]-day.clock.exit_ms>WINDOW))
    return row,k if resolved else end-1


def replay(day,signals,c,ready):
    by_index={}
    for e in signals:
        i=day.audit_signal(e)
        by_index.setdefault(i,set()).add(e["direction"])
    ledger_rows=[]
    ignored=ambiguous=0
    busy_until=-1
    for i,ds in sorted(by_index.items()):
        if len(ds)>1:
            ambiguous+=1
            continue
        if i<busy_until:
            ignored+=1
            continue
        row,until=trade(day,i,next(iter(ds)),c)
        busy_until=max(i,until)
        ledger_rows.append(row)
    closed=[r for r in ledger_rows if r["status"]=="closed"]
    incomplete=any(r["status"].startswith("censored") or r.get("late_session_exit",False)
                   for r in ledger_rows)
    complete=bool(ready and day.exit_ready and not incomplete)
    balance=peak=trough=dd=0
    for r in ledger_rows:
        if "mark_low" not in r:
            continue
        trough=min(trough,balance+r["mark_low"])
        dd=max(dd,peak-(balance+r["mark_low"]),r["mark_drawdown"])
        peak=max(peak,balance+r["mark_high"])
        if r["status"]=="closed":
            balance+=r["net_usd"]
    return {"ready":ready,"complete":complete,"signals":len(signals),
            "ignored_busy":ignored,"ambiguous":ambiguous,"trades":ledger_rows,
            "closed_trades":len(closed),"observed_net_usd":sum(r["net_usd"] for r in closed),
            "mark_low":trough,"mark_high":peak,"mark_drawdown":dd,
            "net_usd":balance if complete else None,
            "long_usd":sum(r["matched_long_usd"] for r in closed) if complete else None,
            "reverse_usd":sum(r["matched_reverse_usd"] for r in closed) if complete else None}


def aggregate(rows):
    complete=[r for r in rows if r["complete"]]
    trades=[t for r in complete for t in r["trades"] if t["status"]=="closed"]
    net=sum(t["net_usd"] for t in trades)
    wins=sum(t["net_usd"]>0 for t in trades)
    gross_win=sum(max(0,t["net_usd"]) for t in trades)
    gross_loss=sum(max(0,-t["net_usd"]) for t in trades)
    balance=peak=dd=0
    for r in complete:
        dd=max(dd,peak-(balance+r["mark_low"]),r["mark_drawdown"])
        peak=max(peak,balance+r["mark_high"])
        balance+=r["net_usd"]
    n=len(trades)
    return {"calendar_days":len(rows),"complete_days":len(complete),
            "signal_labels":sum(r["signals"] for r in rows),
            "closed_trades_all_days":sum(r["closed_trades"] for r in rows),
            "closed_trades":n,"active_days":sum(r["closed_trades"]>0 for r in complete),
            "trades_per_complete_day":n/len(complete) if complete else None,
            "trades_per_calendar_day":n/len(rows) if rows else None,
            "net_usd":net,"net_per_trade_usd":net/n if n else None,
            "win_rate":wins/n if n else None,"profit_factor":gross_win/gross_loss if gross_loss else None,
            "gross_profit_usd":gross_win,"gross_loss_usd":gross_loss,
            "matched_long_usd":sum(r["long_usd"] for r in complete),
            "matched_reverse_usd":sum(r["reverse_usd"] for r in complete),
            "conditional_observed_drawdown_usd":dd if complete else None,
            "ignored_busy":sum(r["ignored_busy"] for r in rows),
            "ambiguous":sum(r["ambiguous"] for r in rows),
            "entry_expired":sum(t["status"]=="expired" for r in rows for t in r["trades"]),
            "censored":sum(t["status"].startswith("censored") for r in rows for t in r["trades"]),
            "exit_reasons":dict(Counter(t["reason"] for t in trades)),
            "promotion_allowed":False}


def triage(matrix,family):
    keys=[family+"-"+c.name for c in COSTS]
    # Compare identical daily support, not different censoring sets.
    common=[i for i in range(len(matrix[keys[0]]))
            if all(matrix[k][i]["complete"] for k in keys)]
    stats=[aggregate([matrix[k][i] for i in common]) for k in keys]
    ref,con,stress=stats
    years={str(y):sum(matrix[keys[0]][i]["net_usd"] for i in common
                     if matrix[keys[0]][i]["date"].startswith(str(y))) for y in range(2015,2022)}
    n=ref["closed_trades"]
    checks={"coverage":len(common)>=0.90*len(matrix[keys[0]]),
            "annual_coverage":all(sum(matrix[keys[0]][i]["date"].startswith(str(y)) for i in common)
                 >=0.70*sum(r["date"].startswith(str(y)) for r in matrix[keys[0]]) for y in range(2015,2022)),
            "sample":n>=100 and ref["active_days"]>=50,
            "expectancy":n>0 and ref["net_per_trade_usd"]>=5,
            "profit_factor":ref["gross_profit_usd"]>0 and
                 ref["gross_profit_usd"]>=1.3*ref["gross_loss_usd"],
            "positive_net":ref["net_usd"]>0,
            "matched_long":ref["net_usd"]>ref["matched_long_usd"],
            "positive_years":sum(v>0 for v in years.values())>=4,
            "conservative":con["net_usd"]>0,"stress":stress["net_usd"]>0}
    status=("insufficient_evidence" if not all(checks[k] for k in ("coverage","annual_coverage","sample"))
            else "interesting_for_followup" if all(checks.values()) else "no_priority")
    return {"status":status,"checks":checks,"common_days":len(common),
            "common_results":dict(zip((c.name for c in COSTS),stats)),
            "annual_reference_net_usd":years,"promotion_allowed":False}


def plan():
    return {"id":PLAN_ID,"kind":"exploratory_costed_entry_screen",
            "question":"Which frozen seven-family signals survive a common fixed-bracket costed replay?",
            "inputs":"Exact existing EURUSD 2015–2021 inventory and FREQ-003 artifact",
            "method":"Reproduce all frozen signals before outcomes; independent family/cost paths; one lot, fixed 10 pip target and stop; executable quote sides; three cost scenarios",
            "decision_rule":"21 comparisons; common daily support; >=90% overall and >=70% annual coverage; >=100 trades on >=50 days; >=USD5/trade, PF>=1.3, positive net and matched-long excess, >=4 positive years, conservative and stress net positive. Descriptive only. Report frequency, no selection by maximum return.",
            "source_sha256":SOURCE_SHA,"inventory_sha256":INVENTORY_SHA256,"qa_sha256":QA_SHA256,
            "trial_budget":21,"families":list(ALL),"costs":[asdict(c) for c in COSTS],
            "fee_roundtrip_usd":FEE,"target_pipettes":TARGET,"stop_pipettes":STOP,
            "target_trade_through_pipettes":1,"gap_ms":GAP,"entry_service_ms":WINDOW,
            "execution_policy":"Quote-side market entry on later raw event after latency; target-first on same quote as eligible stop/session exit; stop trigger and delayed market close; scheduled close 09:30 plus latency; no entry from subsequent quote spread filter; same-family opposite simultaneous signals skipped; existing exit processed first; gap/terminal censoring",
            "limitations":"No structural stops, news filter, actual FTMO execution calibration, portfolio occupancy, true missing-day equity path or confirmatory inference; reference fee provisional USD5/lot, costs modeled; signal replication is not independent author fidelity review",
            "reserved_validation_allowed":False,"live_execution_allowed":False}


def run():
    root=ledger.ROOT.resolve()
    git=lambda *a:subprocess.check_output(["git","-C",str(root),*a],text=True).strip()
    head=git("rev-parse","HEAD")
    check(git("branch","--show-current")=="main" and head==git("rev-parse","origin/main")
          and not git("status","--porcelain"),"Use clean synchronized main")
    db=root/"local/registry.sqlite3"
    source=root/SOURCE
    check(ledger.DB==db and db.is_file() and db.resolve()==db
          and (root/"local").resolve()==root/"local"
          and source.resolve(strict=True)==source,"Canonical private evidence required")
    check(not any(Path(str(db)+s).exists() for s in ("-wal","-shm","-journal")),"Registry busy")
    payload=source.read_bytes()
    check(sha256(payload).hexdigest()==SOURCE_SHA,"Signal report hash mismatch")
    prior=json.loads(payload)
    dates=list(weekdays())
    rows=prior["daily"]
    check(prior["plan"]["id"]=="BOOK-010-FREQ-003"
          and prior["aggregate"]["labels"]==LABELS
          and prior["aggregate"]["combined_opportunities"]==9769
          and [r["date"] for r in rows]==[d.isoformat() for d in dates],
          "Frozen signal report identity mismatch")
    lock=root/"local/book010-discovery.lock"
    with lock.open("x") as f:
        f.write(PLAN_ID)
    attempt=None
    try:
        spec=plan()
        code=ledger.code_hash()
        ledger.register(spec,db=db)
        attempt=ledger.start(PLAN_ID,{"commit":head,"plan_sha256":sha256(encode(spec).encode()).hexdigest(),
                                      "source_sha256":SOURCE_SHA},db=db,once=True)
        out=source.parent.parent/("bracket-"+attempt)
        out.mkdir(exist_ok=False)
        entries={e.day:e for e in verify_inventory(root)}
        audit_counts=Counter()
        print("Auditing all seven frozen signal families before P&L",flush=True)
        for i,(day,row) in enumerate(zip(dates,rows),1):
            quotes=load_day(root,entries[day]) if day in entries else ()
            audit_counts.update(audit(day,quotes,row))
            if i%200==0:
                print(f"Audited {i}/1827 days",flush=True)
        check({f:audit_counts[f] for f in ALL}==LABELS,"Signal audit count mismatch")
        audit_sha=write_new(out/"signal_audit.json",dict(audit_counts))
        print("Signal audit passed:",dict(audit_counts),flush=True)
        print("Replaying 21 fixed comparisons",flush=True)
        matrix={f+"-"+c.name:[] for f in ALL for c in COSTS}
        day_hashes=[]
        raw=0
        for i,(date_,row) in enumerate(zip(dates,rows),1):
            quotes=load_day(root,entries[date_]) if date_ in entries else ()
            raw+=len(quotes)
            day=Day(date_,quotes)
            labels=row["prior_signals"]+row["signals"]
            daily={}
            for f in ALL:
                signals=[e for e in labels if e["family"]==f]
                for c in COSTS:
                    name=f+"-"+c.name
                    result=replay(day,signals,c,row["ready"])
                    result["date"]=row["date"]
                    daily[name]=result
                    matrix[name].append(result)
            day_hashes.append((row["date"],write_new(out/(row["date"]+".json"),daily)))
            if i%200==0 or i==len(rows):
                print(f"Replayed {i}/1827 days",flush=True)
        check(raw==EXPECTED_TICKS and ledger.code_hash()==code and git("rev-parse","HEAD")==head,
              "Replay input/code identity mismatch")
        report={"plan":spec,"audit_sha256":audit_sha,"day_files":day_hashes,
                "results":{k:aggregate(v) for k,v in matrix.items()},
                "annual":{k:{str(y):aggregate([r for r in v if r["date"].startswith(str(y))])
                             for y in range(2015,2022)} for k,v in matrix.items()},
                "triage":{f:triage(matrix,f) for f in ALL},
                "scope":"exploratory entry screen; no portfolio or promotion"}
        digest=write_new(out/"summary.json",report)
        for day,h in day_hashes:
            check(sha256((out/(day+".json")).read_bytes()).hexdigest()==h,"Daily artifact mismatch")
        check(sha256((out/"summary.json").read_bytes()).hexdigest()==digest,"Summary mismatch")
        ledger.finish(attempt,"completed",{"artifact":str((out/"summary.json").relative_to(root)),
                     "sha256":digest,"audit_sha256":audit_sha,"triage":report["triage"]},db=db)
    except BaseException as exc:
        if attempt:
            ledger.finish(attempt,"error",{"error":type(exc).__name__,"retry_allowed":False},db=db)
        raise
    finally:
        lock.unlink()
    print(json.dumps(report["triage"],indent=2))
    print("Summary:",out/"summary.json")
    print("SHA256:",digest)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--run",action="store_true",help="Approve exact fixed-bracket exploratory run")
    args=parser.parse_args()
    if args.run:
        run()
    else:
        print(json.dumps(plan(),indent=2))


if __name__=="__main__":
    main()
