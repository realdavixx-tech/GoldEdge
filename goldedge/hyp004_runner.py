"""HYP-004 frozen discovery-only runner. No broker or reserved data access."""
import argparse
import csv
import gzip
import time
from contextlib import ExitStack
import json
import math
from collections import Counter
from datetime import datetime,timezone
from . import ledger
from .continuous_full import DAYS,digest,write_json
from .data_qa import SOURCE,SOURCE_ID,require
from .discovery_replay import DiscoveryArchive,bounds
from .hyp002_runner import EquityPath,local_date,process_day,MANIFEST_SHA
from .hyp004_core import ARMS,SCENARIOS,RangeSignal,MatchedBreakout
from .orb_cov import day_row
from .hyp004_stats import infer

COV_ID="7b5422b4-aeeb-4acc-ac64-ba9cad76fcaa"
REPORT_SHA="c3562392d2dbd1cee89ac6aed36fbf8f973681183147ffd1c898a8c52de1ee1f"
DAYS_SHA="b885aabba366a296d3142458d5c6d7ab230608ce9d935b62548e25a9fe29fcc2"
ALL_ARMS=(*ARMS,"flat")


def bind_coverage(records,folder=None):
    folder=folder or ledger.ROOT/"local"/"orb-cov-001"/"results"/COV_ID
    require(digest(folder/"report.json")==REPORT_SHA and digest(folder/"days.csv")==DAYS_SHA,
            "ORB coverage checksum mismatch")
    matches=[r for r in records if r["plan"]=="ORB-COV-001" and r["attempt"]==COV_ID
             and r["status"]=="completed"]
    require(len(matches)==1,"Completed ORB coverage attempt missing")
    e=matches[0]["evidence"]
    require(e["report_sha256"]==REPORT_SHA and e["days_sha256"]==DAYS_SHA,
            "ORB coverage ledger mismatch")
    r=json.loads((folder/"report.json").read_text(encoding="utf-8"))
    require(r["attempt"]==COV_ID and r["status"]=="timing_gate_pass" and
            r["source_attempt"]==SOURCE_ID and r["manifest_sha256"]==MANIFEST_SHA and
            r["days_sha256"]==DAYS_SHA and r["yearly_gate"]=={str(y):True for y in range(2015,2022)},
            "ORB coverage report mismatch")
    with (folder/"days.csv").open(encoding="utf-8",newline="") as f:
        rows=list(csv.DictReader(f))
    require([r["date_ny"] for r in rows]==[str(d) for d in DAYS if d.weekday()<5],
            "ORB coverage calendar mismatch")
    return {r["date_ny"]:r for r in rows}


def decision(day,quotes,archive_status,expected):
    stamps=[q.ts for q in quotes]
    require(all(a<b for a,b in zip(stamps,stamps[1:])),"Nonchronological day")
    gaps=[i for i in range(1,len(stamps)) if stamps[i]-stamps[i-1]>60000]
    observed={"archive_status":archive_status,**day_row(day,stamps,gaps)}
    require(set(expected)==set(observed),"Coverage columns mismatch")
    for k,v in observed.items():
        require(expected[k]==("" if v is None else str(v)),"Coverage mismatch "+k)
    s=RangeSignal(day)
    for q in quotes:
        if q.ts>=s.cutoff:
            break
        if q.ts>=s.start and s.step(q) is not None:
            break
    row=s.terminal(s.cutoff)
    ready=observed["range_10s"]
    require(row["reason"] in ("signal","no_signal","zero_width") if ready=="range_ready"
            else row["reason"]==ready,"Range readiness mismatch")
    return {**row,"date":str(day),"coverage_reason":ready,
            "coverage_hold_gaps":observed["observation_hold_gaps"]}


class BreakoutRun:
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
        require(row["reason"]=="signal","Unexpected execution event")
        self.counts["signal"]+=1
        if self.active is not None:
            self.issue("overlapping_signal",t)
            self.counts["overlap"]+=1
            return
        self.active=MatchedBreakout(row,self.scenario)
        self.active_row=row

    def finish(self,t):
        s=self.active.snapshot(t)
        if s["status"] not in ("closed","entry_expired"):
            return
        self.counts[s["status"]]+=1
        if s["status"]=="closed":
            d=local_date(t)
            if any(local_date(v["entry"][0])!=local_date(v["exit"][0]) for v in s["arms"].values()):
                self.issue("overnight_trade",t)
            for a,v in s["arms"].items():
                fills=[e for e in v["events"] if e["kind"] in ("entry_fill","exit_fill")]
                require(len(fills)==2,"Fill audit mismatch")
                mids=[(e["bid"]+e["ask"])/2 for e in fills]
                v["mid_gross_usd"]=v["direction"]*10*(mids[1]-mids[0])
                v["execution_cost_usd"]=v["mid_gross_usd"]-v["gross_usd"]
                require(v["execution_cost_usd"]>=-1e-8,"Negative adverse cost")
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
                self.paths[a].mark(d,self.paths[a].balance+r.last_mark)
        if self.mark_writer is not None and all(r.entry is not None for r in m.replays.values()):
            self.mark_writer.writerow([q.ts,m.decision_ms,*(self.paths[a].equity for a in ARMS)])
        # Snapshot only when terminal, avoiding unnecessary per-tick copies.
        first=m.replays[ARMS[0]]
        if first.exit is not None or first.expired:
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
        require(self.counts["signal"]==self.counts["closed"]+self.counts["entry_expired"]+
                self.counts["overlap"]+int(self.active is not None),"Order denominator mismatch")


def replay_day(day,quotes,row,runs):
    process_day(day,quotes,[row] if row and row["reason"]=="signal" else [],runs)


def summarize(run,dates):
    out={}
    for a,p in run.paths.items():
        daily=[p.daily[d] for d in dates]
        trades=[r["arms"][a] for r in run.records if r["status"]=="closed"] if a!="flat" else []
        pnl=[v["net_closed_pnl"] for v in trades]
        net=math.fsum(v["net"] for v in daily)
        if not run.issues:
            require(abs(net-(p.balance-100000.))<1e-6 and abs(net-math.fsum(pnl))<1e-6,
                    "Daily/trade/balance reconciliation failed")
        out[a]={"net_usd":net,"mean_daily_usd":net/len(dates),"closed_trades":len(trades),
                "longs":sum(v["direction"]==1 for v in trades),
                "shorts":sum(v["direction"]==-1 for v in trades),
                "gross_usd":math.fsum(v["gross_usd"] for v in trades),
                "commission_usd":math.fsum(v["commission_usd"] for v in trades),
                "mid_gross_usd":math.fsum(v["mid_gross_usd"] for v in trades),
                "execution_cost_usd":math.fsum(v["execution_cost_usd"] for v in trades),
                "mean_net_trade_usd":math.fsum(pnl)/len(pnl) if pnl else None,
                "worst_trade_usd":min(pnl) if pnl else None,"best_trade_usd":max(pnl) if pnl else None,
                "turnover_oz":20*len(trades),"exposure_ms":sum(v["exit"][0]-v["entry"][0] for v in trades),
                "max_observed_drawdown_usd":p.drawdown,
                "worst_daily_equity_decline_usd":max(v["opening"]-v["low"] for v in daily),
                "ending_balance":p.balance,"observed_marks":p.marks,
                "worst_daily_net_usd":min(v["net"] for v in daily),
                "trade_pnl_quantiles":{str(k):sorted(pnl)[math.ceil(k*len(pnl)/100)-1] if pnl else None
                                      for k in (1,5,50,95,99)},
                "year_net_usd":{y:math.fsum(p.daily[d]["net"] for d in dates if d[:4]==y)
                                for y in sorted({d[:4] for d in dates})}}
    return out


def promotion(summaries,inference,issues):
    b,s=(summaries[k]["breakout"] for k in ("base","stress"))
    sample=all(summaries[k][a]["closed_trades"]>=200 for k in SCENARIOS for a in ARMS)
    checks={"sample":sample and b["longs"]>=50 and b["shorts"]>=50,
            "paired":bool(inference and inference["blocks"]["5"]["paired_screen_pass"]),
            "positive_base":b["mean_daily_usd"]>0,"positive_stress":s["mean_daily_usd"]>0,
            "risk":all(v["max_observed_drawdown_usd"]<5000 and v["worst_daily_equity_decline_usd"]<1000
                       for v in (b,s)),"integrity":not any(issues.values())}
    status=("inconclusive" if not checks["integrity"] or not checks["sample"] else
            "accepted" if all(checks.values()) else "rejected")
    return status,checks


def evaluate(runs,dates):
    require(len(dates)==1827,"Weekday denominator mismatch")
    summaries={k:summarize(r,dates) for k,r in runs.items()}
    issues={k:r.issues for k,r in runs.items()}
    base=runs["base"].paths
    differences=[base["breakout"].daily[d]["net"]-base["long"].daily[d]["net"] for d in dates]
    inference=None if any(issues.values()) else infer(dates,differences)
    status,checks=promotion(summaries,inference,issues)
    return {"status":status,"summaries":summaries,"issues":issues,"inference":inference,"checks":checks}


ID="HYP-004"
PLAN=ledger.ROOT/"experiments"/"hyp-004.json"
BASE=ledger.ROOT/"local"/"hyp-004"/"results"


def registered_plan(records,plan):
    require(plan["id"]==ID and any(r["plan"]==ID and r["spec"]==plan for r in records),
            "Register exact HYP-004 plan first")
    require(not any(r["plan"]==ID and r["attempt"] is not None for r in records),
            "Existing HYP-004 attempt; review before any repeat")


def replay_archive(archive,coverage,runs,writer,days=DAYS,progress=None):
    """Fixed calendar only; coverage is consumed once, including no-trade days."""
    require(tuple(days)==tuple(DAYS),"Discovery calendar must remain fixed")
    counts=Counter()
    dates=[]
    ticks=0
    for i,day in enumerate(days,1):
        status,n,stream=archive.day(day)
        quotes=list(stream)
        require(len(quotes)==n,"Daily tick count mismatch")
        ticks+=n
        row=None
        if day.weekday()<5:
            d=str(day)
            dates.append(d)
            row=decision(day,quotes,status,coverage.pop(d))
            counts[row["reason"]]+=1
            writer.write(json.dumps(row,allow_nan=False)+"\n")
        replay_day(day,quotes,row,runs)
        if progress is not None:
            progress(i,ticks)
    require(ticks==299464400 and len(dates)==1827 and not coverage and
            sum(counts.values())==1827,"Archive/day denominator mismatch")
    for r in runs.values():
        r.terminal(bounds(days[-1])[1]-1)
        require(r.counts["signal"]==counts["signal"],"Signal denominator mismatch")
    return dates,counts,ticks


def preserve(out,runs,partial=False):
    prefix="partial_" if partial else ""
    for k,r in runs.items():
        write_json(out/(k+"_"+prefix+"trades.json"),r.records)
        write_json(out/(k+"_"+prefix+"daily.json"),{a:p.daily for a,p in r.paths.items()})
        if partial and r.active is not None:
            t=r.active.last_ts if r.active.last_ts is not None else r.active.decision_ms
            write_json(out/(k+"_partial_active.json"),r.active.snapshot(t))


def run():
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    records=list(ledger.history())
    registered_plan(records,plan)
    plan_sha=digest(PLAN)
    code_sha=ledger.code_hash()
    require(digest(SOURCE/"manifest.json")==MANIFEST_SHA,"Manifest mismatch")
    coverage=bind_coverage(records)
    archive=DiscoveryArchive()
    attempt=ledger.start(ID,{"plan_sha256":plan_sha,"manifest_sha256":MANIFEST_SHA,
        "coverage_attempt":COV_ID,"coverage_report_sha256":REPORT_SHA,
        "coverage_days_sha256":DAYS_SHA,"source_attempt":SOURCE_ID,
        "user_attested_authorization":True})
    out=BASE/attempt
    out.mkdir(parents=True)
    path=out/"report.json"
    started=time.monotonic()
    runs={k:BreakoutRun(v) for k,v in SCENARIOS.items()}
    progress_state={"days":0,"ticks":0}
    def progress(i,ticks):
        progress_state.update(days=i,ticks=ticks)
        if i%100==0 or i==len(DAYS):
            print(f"{ID} replay {i}/{len(DAYS)} calendar days",flush=True)
    try:
        with ExitStack() as stack:
            f=stack.enter_context((out/"decisions.jsonl").open("x",encoding="utf-8"))
            for k,r in runs.items():
                stream=stack.enter_context(gzip.open(out/(k+"_active_marks.csv.gz"),
                    "xt",encoding="utf-8",newline="",compresslevel=1))
                r.mark_writer=csv.writer(stream)
                r.mark_writer.writerow(["quote_ms","decision_ms",*ARMS])
            dates,counts,ticks=replay_archive(archive,coverage,runs,f,progress=progress)
        preserve(out,runs)
        result=evaluate(runs,dates)
        require(digest(PLAN)==plan_sha and ledger.code_hash()==code_sha and
                digest(SOURCE/"manifest.json")==MANIFEST_SHA,"Provenance changed during run")
        bind_coverage(list(ledger.history()))
        winner="breakout" if result["status"]=="accepted" else None
        report={**result,"attempt":attempt,"provisional_candidate":winner,
            "source_attempt":SOURCE_ID,"coverage_attempt":COV_ID,"ticks":ticks,
            "weekday_rows":len(dates),"signal_counts":dict(counts),
            "scenario_counts":{k:dict(r.counts) for k,r in runs.items()},
            "plan_sha256":plan_sha,"code_sha256":code_sha,"manifest_sha256":MANIFEST_SHA,
            "coverage_report_sha256":REPORT_SHA,"coverage_days_sha256":DAYS_SHA,
            "files":{p.name:digest(p) for p in sorted(out.iterdir())},
            "elapsed_seconds":time.monotonic()-started,"trading_suitability":"inconclusive",
            "limitations":"Discovery only; fixed size, hypothetical costs, no protective stop. Observed equity is not a continuous risk bound. No FTMO or deployment approval."}
        write_json(path,report)
        ledger.finish(attempt,result["status"],{"report_sha256":digest(path),
            "candidate":winner,"trading_suitability":"inconclusive"})
    except BaseException as exc:
        preserve(out,runs,partial=True)
        write_json(path,{"status":"error","attempt":attempt,"detail":str(exc),
            "progress":progress_state,"issues":{k:r.issues for k,r in runs.items()}})
        ledger.finish(attempt,"error",{"report_sha256":digest(path),"error_type":type(exc).__name__})
        raise
    print(json.dumps({**report,"report":str(path),"report_sha256":digest(path)},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--register",action="store_true")
    p.add_argument("--verify-coverage",action="store_true")
    p.add_argument("--confirm-authorized",action="store_true")
    p.add_argument("--confirm-frozen",action="store_true")
    a=p.parse_args()
    if a.verify_coverage:
        coverage=bind_coverage(list(ledger.history()))
        print(json.dumps({"status":"coverage_verified","days":len(coverage),
            "report_sha256":REPORT_SHA,"days_sha256":DAYS_SHA},indent=2))
        return
    if a.register:
        bind_coverage(list(ledger.history()))
        ledger.register(json.loads(PLAN.read_text(encoding="utf-8")))
        print("Registered "+ID)
        return
    if not a.confirm_authorized or not a.confirm_frozen:
        p.error("Confirm private research authorization and frozen tested implementation")
    run()


if __name__=="__main__":
    main()
