"""HYP-COV-002: fixed half-hour timing-only redesign. No P&L."""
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
from .qa_sessions import local_to_utc, schedule
from .qa_clock import reference_label
from .hyp_cov import stamps_for_day, add as add_original, summarize as summarize_original, passes

PLAN=ledger.ROOT/"experiments"/"hyp-cov-002.json"
BASE=ledger.ROOT/"local"/"hyp-cov-002"/"results"
AGES=(5,10,60)
HOLD=1800000
LATENCY=250
WINDOW=30000


def decision_times(day):
    if day.weekday()>=5:
        return
    base=local_to_utc(day,9)+timedelta(minutes=30)
    for k in range(3):
        yield base+timedelta(hours=k)


def first_in_window(stamps,ready):
    i=bisect_left(stamps,ready)
    return i if i<len(stamps) and stamps[i]<=ready+WINDOW else None


def slot(stamps,gap_ends,t,closed,age):
    row={"reason":"reference_closed","start_age_ms":None,"end_age_ms":None,
         "entry_ms":None,"exit_ms":None,"exit_available":False,"long_gap":None,
         "late_exit_delay_ms":None,"late_exit_censored":None}
    if closed:
        return row
    a=t-HOLD
    i,j=bisect_left(stamps,a)-1,bisect_left(stamps,t)-1
    row["start_age_ms"]=a-stamps[i] if i>=0 else None
    row["end_age_ms"]=t-stamps[j] if j>=0 else None
    if i<0 or j<0:
        row["reason"]="no_prior_endpoint"
    elif row["start_age_ms"]>age*1000 or row["end_age_ms"]>age*1000:
        row["reason"]="stale_endpoint"
    else:
        e=first_in_window(stamps,t+LATENCY)
        if e is None:
            row["reason"]="entry_missing"
        else:
            row["reason"]="joint_ready"
            row["entry_ms"]=stamps[e]
            ready=stamps[e]+HOLD+LATENCY
            x=bisect_left(stamps,ready)
            if x<len(stamps) and stamps[x]<=ready+WINDOW:
                row["exit_ms"]=stamps[x]
                row["exit_available"]=True
                row["long_gap"]=bisect_right(gap_ends,x)>bisect_right(gap_ends,i)
            elif x<len(stamps):
                row["late_exit_delay_ms"]=stamps[x]-ready
                row["late_exit_censored"]=False
            else:
                row["late_exit_censored"]=True
    return row


def add(c,row):
    add_original(c,row)
    if row["reason"]=="joint_ready" and not row["exit_available"]:
        if row["late_exit_censored"]:
            require(row["late_exit_delay_ms"] is None,"Censored delay cannot be observed")
            c["late_exit_censored"]+=1
        else:
            delay=row["late_exit_delay_ms"]
            require(type(delay) is int and delay>WINDOW,"Invalid late exit delay")
            c["late_exit_observed"]+=1
            c["max_late_exit_delay_ms"]=max(c["max_late_exit_delay_ms"],delay)


def summarize(c):
    result=summarize_original(c)
    require(c["exit_missing"]==c["late_exit_observed"]+c["late_exit_censored"],
            "Late-exit partition mismatch")
    return {**result,"late_exit_observed":c["late_exit_observed"],
            "late_exit_censored":c["late_exit_censored"],
            "max_late_exit_delay_ms":c["max_late_exit_delay_ms"] if c["late_exit_observed"] else None}


def run():
    import polars as pl
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    records=list(ledger.history())
    require(any(e["plan"]==plan["id"] and e["spec"]==plan for e in records),"Register exact plan first")
    require(plan["id"]=="HYP-COV-002","Wrong plan ID")
    archive=DiscoveryArchive()
    attempt=ledger.start(plan["id"],{"source_attempt":SOURCE_ID,"plan_sha256":digest(PLAN),
          "manifest_sha256":digest(SOURCE/"manifest.json"),"polars":pl.__version__,
          "user_attested_authorization":True})
    out=BASE/attempt
    out.mkdir(parents=True)
    path=out/"report.json"
    started=time.monotonic()
    try:
        grouped=defaultdict(Counter)
        total_ticks=0
        slots_path=out/"slots.csv"
        with slots_path.open("w",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=["date_ny","decision_utc","archive_status","age_seconds",
                 "reason","start_age_ms","end_age_ms","entry_ms","exit_ms","exit_available","long_gap",
                 "late_exit_delay_ms","late_exit_censored"])
            w.writeheader()
            for index,day in enumerate(DAYS,1):
                status,stamps,gaps=stamps_for_day(archive,day)
                total_ticks+=len(stamps)
                day_start,day_end=bounds(day)
                intervals=schedule(day)
                for dt in decision_times(day):
                    t=int(dt.timestamp())*1000
                    require(day_start<=t-HOLD and t+1920000<day_end,"Slot crosses UTC date")
                    closed=any(reference_label(dt+timedelta(minutes=m),intervals)!="open_reference"
                               for m in range(-30,33))
                    for age in AGES:
                        row=slot(stamps,gaps,t,closed,age)
                        w.writerow({"date_ny":str(day),"decision_utc":dt.isoformat(),
                                    "archive_status":status,"age_seconds":age,**row})
                        add(grouped[(str(day.year),age)],row)
                        add(grouped[("all",age)],row)
                if index%250==0 or index==len(DAYS):
                    print(f"Timing coverage {index}/{len(DAYS)} calendar days",flush=True)
        groups={year:{str(age):summarize(grouped[(year,age)]) for age in AGES}
                for year in ["all",*(str(y) for y in range(2015,2022))]}
        for year in groups:
            expected=3*sum(d.weekday()<5 and (year=="all" or str(d.year)==year) for d in DAYS)
            require(all(groups[year][str(age)]["slots"]==expected for age in AGES),
                    "Calendar denominator mismatch")
        for age in AGES:
            for key in ("slots","reference_closed","no_prior_endpoint","stale_endpoint","entry_missing",
                        "joint_ready","exit_available","exit_missing","long_gap","no_long_gap"):
                require(groups["all"][str(age)][key]==sum(groups[str(y)][str(age)][key]
                    for y in range(2015,2022)),"Annual reconciliation mismatch")
        require(total_ticks==sum(r.get("ticks",0) for r in archive.rows.values()),"Archive tick total mismatch")
        yearly_gate={str(y):passes(groups[str(y)]["10"]) for y in range(2015,2022)}
        for age in AGES:
            for key in ("late_exit_observed","late_exit_censored"):
                require(groups["all"][str(age)][key]==sum(groups[str(y)][str(age)][key]
                    for y in range(2015,2022)),"Annual late-exit reconciliation mismatch")
        status="timing_gate_pass" if all(yearly_gate.values()) else "inconclusive"
        report={"status":status,"source_attempt":SOURCE_ID,"attempt":attempt,"ticks":total_ticks,
                "primary_age_seconds":10,"yearly_gate":yearly_gate,"groups":groups,
                "plan_sha256":digest(PLAN),"manifest_sha256":digest(SOURCE/"manifest.json"),
                "code_sha256":ledger.code_hash(),"slots_sha256":digest(slots_path),
                "elapsed_seconds":time.monotonic()-started,
                "trading_suitability":"inconclusive",
                "limitations":"Provisional reference calendar; timestamp proxies only; no actual fills, stops, price returns or P&L. Gap flag conditional on timely exit; late exit delay measured after readiness within same UTC date. Original HYP-COV-001 unchanged."}
        write_json(path,report)
        ledger.finish(attempt,"completed" if status=="timing_gate_pass" else "inconclusive",
                      {"status":status,"report_sha256":digest(path),"slots_sha256":report["slots_sha256"],
                       "yearly_gate":yearly_gate,"trading_suitability":"inconclusive"})
    except BaseException as exc:
        write_json(path,{"status":"error","detail":str(exc)})
        ledger.finish(attempt,"error",{"report_sha256":digest(path),"error_type":type(exc).__name__})
        raise
    print(json.dumps({**report,"report":str(path),"report_sha256":digest(path)},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--confirm-authorized",action="store_true")
    args=p.parse_args()
    if not args.confirm_authorized:
        p.error("Confirm applicable private data-use authorization")
    run()


if __name__=="__main__":
    main()
