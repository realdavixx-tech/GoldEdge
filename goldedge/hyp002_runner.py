"""HYP-002 discovery-only runner. No broker connection or live orders."""
import argparse
import csv
import gzip
import json
import math
import time
from bisect import bisect_left
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timezone, timedelta
from . import ledger
from .continuous_full import DAYS,digest,write_json
from .data_qa import SOURCE,SOURCE_ID,require
from .discovery_replay import DiscoveryArchive,bounds
from .hyp_cov002 import BASE as COV_BASE,slot as coverage_slot,decision_times
from .hyp002_core import ARMS,SCENARIOS,INITIAL,HOLD,day_signals,MatchedOrders,reference_closed
from .hyp002_stats import infer,CANDIDATES
from .qa_sessions import ny,local_to_utc

PLAN=ledger.ROOT/"experiments"/"hyp-002.json"
BASE=ledger.ROOT/"local"/"hyp-002"/"results"
COV_ID="c24a1976-774d-4930-ad6f-fb750ee0e024"
REPORT_SHA="773388b98252b1c8dc633bd75dd340e7e18dff1281d7374ba7384e49908680d1"
SLOTS_SHA="33479333016207e4fa53f4840a2926ff6f28e03711ae79e4f40ecb54edbecf09"
MANIFEST_SHA="0203fd9cc189f90a53c4dbeafd9565dbf8d77f344ee51576ede75a1ab8819efa"
ALL_ARMS=(*ARMS,"flat")


def local_date(t):
    return ny(datetime.fromtimestamp(t/1000,timezone.utc)).date()


def bind_coverage(records):
    folder=COV_BASE/COV_ID
    require(digest(folder/"report.json")==REPORT_SHA and digest(folder/"slots.csv")==SLOTS_SHA,
            "Coverage artifact checksum mismatch")
    matches=[r for r in records if r["plan"]=="HYP-COV-002" and
             r["attempt"]==COV_ID and r["status"]=="completed"]
    require(len(matches)==1,"Missing completed coverage attempt")
    evidence=matches[0]["evidence"]
    require(evidence["report_sha256"]==REPORT_SHA and evidence["slots_sha256"]==SLOTS_SHA,
            "Coverage ledger mismatch")
    r=json.loads((folder/"report.json").read_text(encoding="utf-8"))
    require(r["status"]=="timing_gate_pass" and r["source_attempt"]==SOURCE_ID
            and r["manifest_sha256"]==MANIFEST_SHA and r["slots_sha256"]==SLOTS_SHA
            and r["yearly_gate"]=={str(y):True for y in range(2015,2022)},
            "Coverage result mismatch")
    result={}
    with (folder/"slots.csv").open(encoding="utf-8",newline="") as f:
        for row in csv.DictReader(f):
            if row["age_seconds"]!="10":
                continue
            t=int(datetime.fromisoformat(row["decision_utc"]).timestamp())*1000
            require(t not in result,"Duplicate coverage slot")
            result[t]=row
    require(len(result)==5481,"Coverage denominator mismatch")
    return result


def reconcile(day,quotes,signals,coverage):
    stamps=[q.ts for q in quotes]
    gaps=[i for i in range(1,len(stamps)) if stamps[i]-stamps[i-1]>60000]
    for dt,sig in zip(decision_times(day),signals,strict=True):
        t=sig["decision_ms"]
        expected=coverage.pop(t)
        require(expected["date_ny"]==str(day),"Coverage day mismatch")
        r=coverage_slot(stamps,gaps,t,reference_closed(day,dt),10)
        for k,v in r.items():
            require(expected[k]==("" if v is None else str(v)),"Coverage mismatch "+k)
        reason=r["reason"]
        require(sig["reason"]==reason if reason in ("reference_closed","no_prior_endpoint","stale_endpoint")
                else sig["reason"] in ("signal","no_signal"),"Signal observation mismatch")
        sig["coverage_reason"]=reason
        sig["coverage_long_gap"]=r["long_gap"]


class EquityPath:
    def __init__(self):
        self.balance=INITIAL
        self.peak=INITIAL
        self.equity=INITIAL
        self.drawdown=0.
        self.daily={}
        self.marks=0
    def day(self,d):
        key=str(d)
        if key not in self.daily:
            self.daily[key]={"opening":self.equity,"low":self.equity,
                             "high":self.equity,"closing":self.equity,"net":0.}
        return self.daily[key]
    def mark(self,d,equity):
        require(math.isfinite(equity),"Invalid equity")
        row=self.day(d)
        row["low"]=min(row["low"],equity)
        row["high"]=max(row["high"],equity)
        row["closing"]=equity
        self.equity=equity
        self.marks+=1
        self.peak=max(self.peak,equity)
        self.drawdown=max(self.drawdown,self.peak-equity)
    def settle(self,d,pnl):
        self.day(d)["net"]+=pnl
        self.balance+=pnl
        self.mark(d,self.balance)


class ScenarioRun:
    """Process active quotes only; while flat equity is unchanged exactly."""
    def __init__(self,scenario,mark_writer=None):
        self.scenario=scenario
        self.mark_writer=mark_writer
        self.paths={a:EquityPath() for a in ALL_ARMS}
        self.active=None
        self.active_row=None
        self.records=[]
        self.issues=[]
        self.counts=Counter()
    def day(self,d):
        for p in self.paths.values():
            p.day(d)
    def issue(self,kind,t):
        self.issues.append({"kind":kind,"ts":t})
    def submit(self,row):
        t=row["decision_ms"]
        self.advance(t)
        self.counts[row["reason"]]+=1
        if row["reason"]!="signal":
            return
        if self.active is not None:
            self.issue("overlapping_signal",t)
            self.counts["overlap"]+=1
            return
        self.active=MatchedOrders(row,self.scenario)
        self.active_row=row
    def finish(self,t):
        m=self.active
        s=m.snapshot(t)
        if s["status"] not in ("closed","entry_expired"):
            return
        self.counts[s["status"]]+=1
        d=local_date(t)
        if s["status"]=="closed":
            for a,v in s["arms"].items():
                entry,exit=v["entry"],v["exit"]
                if local_date(entry[0])!=local_date(exit[0]):
                    self.issue("overnight_trade",t)
                fills=[e for e in v["events"] if e["kind"] in ("entry_fill","exit_fill")]
                require(len(fills)==2,"Fill audit mismatch")
                mids=[(e["bid"]+e["ask"])/2 for e in fills]
                v["mid_gross_usd"]=v["direction"]*10*(mids[1]-mids[0])
                v["execution_cost_usd"]=v["mid_gross_usd"]-v["gross_usd"]
                require(v["execution_cost_usd"]>=-1e-8,"Negative adverse execution cost")
                self.paths[a].settle(d,v["net_closed_pnl"])
        self.records.append({**s,"signal":self.active_row})
        self.active=None
        self.active_row=None
    def advance(self,t):
        if self.active is not None:
            self.finish(t)
    def quote(self,q):
        if self.active is None:
            return
        m=self.active
        m.step(q)
        d=local_date(q.ts)
        for a,r in m.replays.items():
            if r.entry is not None and r.last_mark is not None:
                if local_date(r.entry[0])!=d and not any(
                    x["kind"]=="overnight_exposure" for x in self.issues):
                    self.issue("overnight_exposure",q.ts)
                self.paths[a].mark(d,self.paths[a].balance+r.last_mark)
        if self.mark_writer is not None and all(r.entry is not None for r in m.replays.values()):
            self.mark_writer.writerow([q.ts,m.decision_ms,*(self.paths[a].equity for a in ARMS)])
        self.finish(q.ts)
    def boundary(self,t):
        self.advance(t)
        if self.active is not None and any(r.entry is not None for r in self.active.replays.values()):
            self.issue("ny_midnight_open",t)
    def terminal(self,t):
        self.advance(t)
        if self.active is not None:
            self.issue("terminal_unresolved",t)
            self.records.append({**self.active.snapshot(t),"signal":self.active_row})


def process_day(day,quotes,signals,runs):
    # NY midnight for the current calendar date lies inside this UTC day.
    midnight=int(local_to_utc(day,0).timestamp())*1000
    events=[(midnight,0,None),*((s["decision_ms"],1,s) for s in signals)]
    events.sort()
    stamps=[q.ts for q in quotes]
    i=0
    for t,kind,row in events:
        j=bisect_left(stamps,t)
        # Quotes strictly before event; equal timestamp quotes handled before
        # decisions, but NY midnight boundary precedes equal-time quotes.
        if kind==1 and j<len(stamps) and stamps[j]==t:
            j+=1
        for q in quotes[i:j]:
            if not any(r.active is not None for r in runs.values()):
                break
            for r in runs.values():
                r.quote(q)
        i=j
        for r in runs.values():
            if kind==0:
                r.boundary(t)
                r.day(day)
            else:
                r.submit(row)
    for q in quotes[i:]:
        if not any(r.active is not None for r in runs.values()):
            break
        for r in runs.values():
            r.quote(q)


def metrics(run,dates):
    out={}
    for a,p in run.paths.items():
        daily=[p.daily[d] for d in dates]
        trades=[r["arms"][a] for r in run.records if r["status"]=="closed"] if a!="flat" else []
        pnl=[x["net_closed_pnl"] for x in trades]
        net=math.fsum(x["net"] for x in daily)
        out[a]={"net_usd":net,"mean_daily_usd":net/len(dates),
                "mean_daily_initial_capital_return":net/len(dates)/INITIAL,
                "gross_usd":math.fsum(x["gross_usd"] for x in trades),
                "commission_usd":math.fsum(x["commission_usd"] for x in trades),
                "mid_gross_usd":math.fsum(x["mid_gross_usd"] for x in trades),
                "execution_cost_usd":math.fsum(x["execution_cost_usd"] for x in trades),
                "closed_trades":len(trades),"longs":sum(x["direction"]==1 for x in trades),
                "shorts":sum(x["direction"]==-1 for x in trades),
                "mean_net_trade_usd":math.fsum(pnl)/len(pnl) if pnl else None,
                "worst_trade_usd":min(pnl) if pnl else None,"best_trade_usd":max(pnl) if pnl else None,
                "worst_daily_net_usd":min(x["net"] for x in daily),
                "turnover_oz":20*len(trades),
                "exposure_ms":sum(x["exit"][0]-x["entry"][0] for x in trades),
                "max_observed_drawdown_usd":p.drawdown,
                "worst_daily_equity_decline_usd":max(x["opening"]-x["low"] for x in daily),
                "ending_balance":p.balance,"observed_marks":p.marks,
                "session_net_usd":{str(h):math.fsum(r["arms"][a]["net_closed_pnl"] for r in run.records
                    if a!="flat" and r["status"]=="closed" and ny(datetime.fromtimestamp(r["decision_ms"]/1000,timezone.utc)).hour==h)
                    for h in (9,10,11)},
                "trade_pnl_quantiles":{str(k):sorted(pnl)[max(0,math.ceil(k*len(pnl)/100)-1)] if pnl else None for k in (1,5,50,95,99)},
                "year_net_usd":{y:math.fsum(p.daily[d]["net"] for d in dates if d.startswith(y))
                                for y in sorted({d[:4] for d in dates})}}
        if not run.issues:
            require(abs(net-(p.balance-INITIAL))<1e-6,"Daily net reconciliation failed")
            require(abs(net-math.fsum(pnl))<1e-6,"Trade net reconciliation failed")
    return out


def promotion(summaries,inference):
    screens={}
    for a in CANDIDATES:
        b,s=summaries["base"][a],summaries["stress"][a]
        sample=all(summaries[k][x]["closed_trades"]>=200 for k in SCENARIOS for x in ARMS)
        sample=sample and b["longs"]>=50 and b["shorts"]>=50
        checks={"sample":sample,"paired":inference["block_results"]["5"][a]["paired_screen_pass"],
                "positive_base":b["mean_daily_usd"]>0,"positive_stress":s["mean_daily_usd"]>0,
                "risk":all(x["max_observed_drawdown_usd"]<5000 and
                           x["worst_daily_equity_decline_usd"]<1000 for x in (b,s))}
        screens[a]={"checks":checks,"qualifies":all(checks.values())}
    winner=next((a for a in CANDIDATES if screens[a]["qualifies"]),None)
    status="accepted" if winner else ("inconclusive" if any(not x["checks"]["sample"] for x in screens.values()) else "rejected")
    return status,winner,screens


def run():
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    records=list(ledger.history())
    require(plan["id"]=="HYP-002" and any(r["plan"]=="HYP-002" and r["spec"]==plan for r in records),
            "Register exact HYP-002 plan first")
    require(not any(r["plan"]=="HYP-002" and r["attempt"] is not None for r in records),
            "Existing HYP-002 attempt: review before any repeat")
    require(digest(SOURCE/"manifest.json")==MANIFEST_SHA,"Manifest mismatch")
    coverage=bind_coverage(records)
    archive=DiscoveryArchive()
    attempt=ledger.start("HYP-002",{"plan_sha256":digest(PLAN),"manifest_sha256":MANIFEST_SHA,
                                    "coverage_attempt":COV_ID,"coverage_report_sha256":REPORT_SHA,
                                    "user_attested_authorization":True})
    out=BASE/attempt
    out.mkdir(parents=True)
    path=out/"report.json"
    started=time.monotonic()
    runs={k:ScenarioRun(v) for k,v in SCENARIOS.items()}
    dates=[]
    signals_count=Counter()
    ticks=0
    try:
        with ExitStack() as stack:
            f=stack.enter_context((out/"decisions.jsonl").open("x",encoding="utf-8"))
            for k,r in runs.items():
                stream=stack.enter_context(gzip.open(out/(k+"_active_marks.csv.gz"),"xt",encoding="utf-8",newline="",compresslevel=1))
                r.mark_writer=csv.writer(stream)
                r.mark_writer.writerow(["quote_ms","decision_ms",*ARMS])
            for index,day in enumerate(DAYS,1):
                status,n,stream=archive.day(day)
                quotes=list(stream)
                require(len(quotes)==n,"Daily tick count mismatch")
                ticks+=n
                signals=list(day_signals(day,quotes))
                reconcile(day,quotes,signals,coverage)
                if day.weekday()<5:
                    dates.append(str(day))
                for row in signals:
                    signals_count[row["reason"]]+=1
                    f.write(json.dumps({"date":str(day),**row},allow_nan=False)+"\n")
                process_day(day,quotes,signals,runs)
                if index%100==0 or index==len(DAYS):
                    print(f"HYP-002 replay {index}/{len(DAYS)} calendar days",flush=True)
        require(ticks==299464400 and len(dates)==1827 and not coverage
                and sum(signals_count.values())==5481,"Archive/slot denominator mismatch")
        for r in runs.values():
            r.terminal(bounds(DAYS[-1])[1]-1)
            require(r.counts["signal"]==r.counts["closed"]+r.counts["entry_expired"]+
                    r.counts["overlap"]+int(r.active is not None),"Order denominator mismatch")
        summaries={k:metrics(r,dates) for k,r in runs.items()}
        issues={k:r.issues for k,r in runs.items()}
        for k,r in runs.items():
            write_json(out/(k+"_trades.json"),r.records)
            write_json(out/(k+"_daily.json"),{a:p.daily for a,p in r.paths.items()})
        if any(issues.values()):
            status,winner,screens="inconclusive",None,{}
            inference=None
        else:
            base=runs["base"].paths
            differences={a:[base[a].daily[d]["net"]-base["long"].daily[d]["net"] for d in dates]
                         for a in CANDIDATES}
            inference=infer(dates,differences)
            status,winner,screens=promotion(summaries,inference)
        report={"status":status,"provisional_candidate":winner,"attempt":attempt,
                "source_attempt":SOURCE_ID,"coverage_attempt":COV_ID,"ticks":ticks,
                "weekday_rows":len(dates),"signal_counts":dict(signals_count),
                "scenario_counts":{k:dict(r.counts) for k,r in runs.items()},
                "issues":issues,"summaries":summaries,"inference":inference,"screens":screens,
                "plan_sha256":digest(PLAN),"code_sha256":ledger.code_hash(),
                "files":{p.name:digest(p) for p in sorted(out.iterdir())},
                "elapsed_seconds":time.monotonic()-started,
                "trading_suitability":"inconclusive",
                "limitations":"Discovery only; hypothetical costs, no stop or broker calibration. Observed equity not a continuous loss bound. No deployment approval."}
        write_json(path,report)
        ledger.finish(attempt,status,{"report_sha256":digest(path),"candidate":winner,
                                      "trading_suitability":"inconclusive"})
    except BaseException as exc:
        for k,r in runs.items():
            write_json(out/(k+"_partial_trades.json"),r.records)
            if r.active is not None:
                write_json(out/(k+"_partial_active.json"),r.active.snapshot(r.active.last_ts or r.active.decision_ms))
            write_json(out/(k+"_partial_daily.json"),{a:p.daily for a,p in r.paths.items()})
        write_json(path,{"status":"error","detail":str(exc),"ticks_processed":ticks,
                        "issues":{k:r.issues for k,r in runs.items()}})
        ledger.finish(attempt,"error",{"report_sha256":digest(path),"error_type":type(exc).__name__})
        raise
    print(json.dumps({**report,"report":str(path),"report_sha256":digest(path)},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--confirm-authorized",action="store_true")
    p.add_argument("--confirm-frozen",action="store_true")
    a=p.parse_args()
    if not a.confirm_authorized or not a.confirm_frozen:
        p.error("Confirm private research authorization and frozen tested implementation")
    run()


if __name__=="__main__":
    main()
