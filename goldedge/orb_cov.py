"""ORB-COV-001: fixed NY session timestamp feasibility, no price outcomes."""
import argparse
import csv
import json
import time
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from datetime import timedelta
from . import ledger
from .continuous_full import DAYS, digest, write_json
from .data_qa import SOURCE, SOURCE_ID, require
from .discovery_replay import DiscoveryArchive, bounds
from .hyp_cov import stamps_for_day
from .hyp002_runner import MANIFEST_SHA
from .qa_sessions import local_to_utc, schedule

ID="ORB-COV-001"
PLAN=ledger.ROOT/"experiments"/"orb-cov-001.json"
AGES=(5,10,60)
LATENCIES={"base":250,"stress":500}
MINUTE=60000
WINDOW=30000


def clocks(day):
    start=local_to_utc(day,9)+timedelta(minutes=30)
    end=local_to_utc(day,10)
    stop=local_to_utc(day,11)
    exit_=local_to_utc(day,12)
    closed=any(a<exit_+timedelta(minutes=1) and b>start for a,b,_ in schedule(day))
    return tuple(int(t.timestamp())*1000 for t in (start,end,stop,exit_)),closed


def range_state(stamps,gaps,a,b,age):
    i=bisect_left(stamps,a)
    j=bisect_left(stamps,b)
    if i==j:
        return "empty_range",None,None,0
    first=stamps[i]-a
    last=b-stamps[j-1]
    n=bisect_left(gaps,j)-bisect_right(gaps,i)
    reason=("stale_range" if first>age*1000 or last>age*1000 else
            "range_gap" if n else "range_ready")
    return reason,first,last,n


def probe(stamps,mark,latency,cutoff=None):
    ready=mark+latency
    i=bisect_left(stamps,ready)
    if i==len(stamps):
        return None,None
    actual=stamps[i]
    return (actual if actual<=ready+WINDOW and
            (cutoff is None or actual<cutoff) else None),actual-ready


def day_row(day,stamps,gaps):
    (a,b,c,d),closed=clocks(day)
    start,end=bounds(day)
    require(start<=a<b<c<d and d+MINUTE<end,"Clock outside UTC day")
    row={"date_ny":str(day),"reference_closed":closed}
    for age in AGES:
        state,first,last,n=range_state(stamps,gaps,a,b,age)
        row[f"range_{age}s"]="reference_closed" if closed else state
        if age==10:
            row.update(first_delay_ms=first,last_age_ms=last,range_gaps=n)
    # A gap intersects the window iff its end > start and start < end.
    lo=bisect_right(stamps,b)
    hi=bisect_left(stamps,d)+1
    row["observation_hold_gaps"]=bisect_left(gaps,hi)-bisect_left(gaps,lo)
    row["observation_hold_gaps"]=max(0,row["observation_hold_gaps"])
    primary=row["range_10s"]=="range_ready"
    for name,latency in LATENCIES.items():
        entries=sum(probe(stamps,t,latency,c)[0] is not None
                    for t in range(b,c,MINUTE)) if primary else 0
        x,delay=probe(stamps,d,latency) if primary else (None,None)
        row.update({name+"_entry_probes":60 if primary else 0,
                    name+"_entry_available":entries,
                    name+"_exit_available":x is not None if primary else None,
                    name+"_exit_delay_ms":delay,
                    name+"_exit_censored":delay is None if primary else None})
    return row


def add(c,row):
    c["weekdays"]+=1
    if row["reference_closed"]:
        c["reference_closed"]+=1
        return
    c["reference_open"]+=1
    for age in AGES:
        c[f"{age}s_{row[f'range_{age}s']}"]+=1
    if row["range_10s"]!="range_ready":
        return
    c["ready_days_with_observation_hold_gap"]+=int(row["observation_hold_gaps"]>0)
    for name in LATENCIES:
        c[name+"_entry_probes"]+=row[name+"_entry_probes"]
        c[name+"_entry_available"]+=row[name+"_entry_available"]
        c[name+"_exit_available"]+=int(row[name+"_exit_available"])
        if not row[name+"_exit_available"]:
            c[name+"_exit_censored" if row[name+"_exit_censored"] else name+"_exit_late"]+=1


def summary(c):
    n=c["reference_open"]
    ready=c["10s_range_ready"]
    require(c["weekdays"]==n+c["reference_closed"],"Calendar partition mismatch")
    result={k:c[k] for k in ("weekdays","reference_closed","reference_open",
                             "ready_days_with_observation_hold_gap")}
    result["ranges"]={}
    for age in AGES:
        states={s:c[f"{age}s_{s}"] for s in ("range_ready","empty_range","stale_range","range_gap")}
        require(sum(states.values())==n,"Range partition mismatch")
        result["ranges"][str(age)]={**states,"ready_pct":100*states["range_ready"]/n if n else None}
    result["scenarios"]={}
    for name in LATENCIES:
        p,e,x,l,z=(c[name+"_"+k] for k in ("entry_probes","entry_available","exit_available","exit_late","exit_censored"))
        require(p==60*ready and 0<=e<=p and x+l+z==ready,"Service denominator mismatch")
        result["scenarios"][name]={"entry_probes":p,"entry_available":e,
            "entry_available_pct":100*e/p if p else None,"exit_available":x,
            "exit_available_pct":100*x/ready if ready else None,"exit_late":l,"exit_censored":z}
    result["gate_pass"]=bool(n and ready and 100*ready>=95*n and all(
        100*v["entry_available"]>=99*v["entry_probes"] and
        100*v["exit_available"]>=99*ready for v in result["scenarios"].values()))
    return result


def run():
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    records=list(ledger.history())
    require(plan["id"]==ID and any(r["plan"]==ID and r["spec"]==plan for r in records),
            "Register exact plan first")
    require(not any(r["plan"]==ID and r["attempt"] is not None for r in records),
            "Existing attempt; review before retry")
    plan_sha=digest(PLAN)
    code_sha=ledger.code_hash()
    require(digest(SOURCE/"manifest.json")==MANIFEST_SHA,"Manifest mismatch")
    archive=DiscoveryArchive()
    attempt=ledger.start(ID,{"plan_sha256":plan_sha,"source_attempt":SOURCE_ID,
        "manifest_sha256":MANIFEST_SHA,"user_attested_authorization":True})
    out=ledger.ROOT/"local"/"orb-cov-001"/"results"/attempt
    out.mkdir(parents=True)
    path=out/"report.json"
    csv_path=out/"days.csv"
    started=time.monotonic()
    grouped=defaultdict(Counter)
    ticks=0
    try:
        with csv_path.open("x",encoding="utf-8",newline="") as f:
            writer=None
            for i,day in enumerate(DAYS,1):
                status,stamps,gaps=stamps_for_day(archive,day)
                ticks+=len(stamps)
                if day.weekday()<5:
                    row={"archive_status":status,**day_row(day,stamps,gaps)}
                    if writer is None:
                        writer=csv.DictWriter(f,fieldnames=list(row))
                        writer.writeheader()
                    writer.writerow(row)
                    add(grouped[str(day.year)],row)
                    add(grouped["all"],row)
                if i%250==0 or i==len(DAYS):
                    print(f"{ID} {i}/{len(DAYS)} calendar days",flush=True)
        years=[str(y) for y in range(2015,2022)]
        require(ticks==299464400 and grouped["all"]["weekdays"]==1827,"Archive denominator mismatch")
        for k,v in grouped["all"].items():
            require(v==sum(grouped[y][k] for y in years),"Annual reconciliation mismatch")
        groups={y:summary(grouped[y]) for y in ["all",*years]}
        for y in years:
            require(groups[y]["weekdays"]==sum(d.weekday()<5 and str(d.year)==y for d in DAYS),
                    "Annual calendar mismatch")
        require(digest(PLAN)==plan_sha and ledger.code_hash()==code_sha and
                digest(SOURCE/"manifest.json")==MANIFEST_SHA,"Provenance changed")
        gate={y:groups[y]["gate_pass"] for y in years}
        status="timing_gate_pass" if all(gate.values()) else "inconclusive"
        report={"status":status,"attempt":attempt,"source_attempt":SOURCE_ID,
                "ticks":ticks,"yearly_gate":gate,"groups":groups,"plan_sha256":plan_sha,
                "code_sha256":code_sha,"manifest_sha256":MANIFEST_SHA,
                "days_sha256":digest(csv_path),"elapsed_seconds":time.monotonic()-started,
                "trading_suitability":"inconclusive",
                "limitations":"Timestamp-only minute probes, provisional gold calendar, no actual price crossing, execution, stops, return or P&L. Post-range gap diagnostic not an eligibility filter."}
        write_json(path,report)
        ledger.finish(attempt,"completed" if status=="timing_gate_pass" else "inconclusive",
            {"report_sha256":digest(path),"days_sha256":report["days_sha256"],"yearly_gate":gate,
             "trading_suitability":"inconclusive"})
    except BaseException as exc:
        write_json(path,{"status":"error","detail":str(exc),"ticks_processed":ticks})
        ledger.finish(attempt,"error",{"report_sha256":digest(path),"error_type":type(exc).__name__})
        raise
    print(json.dumps({**report,"report":str(path),"report_sha256":digest(path)},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--register",action="store_true")
    p.add_argument("--confirm-authorized",action="store_true")
    p.add_argument("--confirm-frozen",action="store_true")
    a=p.parse_args()
    if a.register:
        ledger.register(json.loads(PLAN.read_text(encoding="utf-8")))
        print("Registered "+ID)
        return
    if not a.confirm_authorized or not a.confirm_frozen:
        p.error("Confirm private data authorization and frozen tested plan")
    run()


if __name__=="__main__":
    main()
