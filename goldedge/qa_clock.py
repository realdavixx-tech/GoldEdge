"""DATA-QA-001 decision-clock freshness and spread diagnostics; no trades."""
import argparse
import csv
import json
import math
import time
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from . import ledger
from .continuous_full import DAYS, digest, write_json
from .data_qa import PLAN, SOURCE, SOURCE_ID, bind_manifest, require
from .qa_sessions import BASE, INTEGRITY_ID, ny, schedule
from .qa_spreads import COVERAGE_ID, STEPS, CAP, labels, quantiles, checked_report

SPREAD_ID="bde1c40d-5bdb-46d3-8d89-e0fc324d909d"
AGES=(1,5,10,60)
UTC=timezone.utc


def previous_quote(stamps,bids,asks,mark,carry):
    i=bisect_left(stamps,mark)-1
    return (stamps[i],bids[i],asks[i]) if i>=0 else carry


def reference_label(t, intervals):
    hits=[label for a,b,label in intervals if a<=t<b]
    require(len(hits)<=1,"Overlapping reference intervals")
    return hits[0] if hits else "open_reference"


class Stats:
    def __init__(self):
        self.marks=0
        self.no_prior=0
        self.fresh=Counter()
        self.hist={k:Counter() for k in STEPS}
        self.sums=Counter()
        self.minima={}
        self.maxima={}
    def add(self,mark,quote):
        self.marks+=1
        if quote is None:
            self.no_prior+=1
            return
        stamp,bid,ask=quote
        age=mark-stamp
        require(age>0,"Noncausal quote")
        for s in AGES:
            self.fresh[s]+=int(age<=s*1000)
        if age>10000:
            return
        require(math.isfinite(bid) and math.isfinite(ask) and 0<bid<=ask,"Invalid quote")
        spread=ask-bid
        for k,v in (("usd",spread),("bps",10000*spread/((bid+ask)/2))):
            self.hist[k][min(CAP,math.floor(v/STEPS[k]))]+=1
            self.sums[k]+=v
            self.minima[k]=min(self.minima.get(k,v),v)
            self.maxima[k]=max(self.maxima.get(k,v),v)
    def merge(self,other):
        self.marks+=other.marks
        self.no_prior+=other.no_prior
        self.fresh.update(other.fresh)
        self.sums.update(other.sums)
        for k in STEPS:
            self.hist[k].update(other.hist[k])
            if k in other.minima:
                self.minima[k]=min(self.minima.get(k,other.minima[k]),other.minima[k])
                self.maxima[k]=max(self.maxima.get(k,other.maxima[k]),other.maxima[k])
    def report(self):
        n=self.fresh[10]
        require(0<=self.fresh[1]<=self.fresh[5]<=n<=self.fresh[60]<=self.marks-self.no_prior,
                "Freshness count mismatch")
        result={"marks":self.marks,"no_prior":self.no_prior,
                "prior_older_than_60s":self.marks-self.no_prior-self.fresh[60],
                "fresh":{str(s):self.fresh[s] for s in AGES},
                "fresh_pct":{str(s):100*self.fresh[s]/self.marks for s in AGES}}
        for k in STEPS:
            require(sum(self.hist[k].values())==n,"Spread histogram count mismatch")
            result[k]=({"mean":self.sums[k]/n,"min":self.minima[k],"max":self.maxima[k],
                        "quantile_bounds":quantiles(self.hist[k],STEPS[k]),
                        "histogram":dict(sorted(self.hist[k].items()))} if n else None)
        return result


def day_marks(day,stamps,bids,asks,carry):
    """1440 UTC boundary marks, including missing days and midnight."""
    start=datetime.combine(day,datetime.min.time(),UTC)
    begin=int(start.timestamp())*1000
    local_day=ny(start).date()
    intervals=schedule(local_day)+schedule(local_day+timedelta(days=1))
    for minute in range(1440):
        t=start+timedelta(minutes=minute)
        mark=begin+60000*minute
        yield t,reference_label(t,intervals),mark,previous_quote(stamps,bids,asks,mark,carry)


def run():
    import polars as pl
    records=list(ledger.history())
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    require(any(e["plan"]==plan["id"] and e["spec"]==plan for e in records),"Register first")
    integ=checked_report(records,INTEGRITY_ID,"integrity")
    cov=checked_report(records,COVERAGE_ID,"coverage_diagnostics")
    spr=checked_report(records,SPREAD_ID,"spread_activity")
    require(integ["technical_status"]=="passed" and integ["source_attempt"]==SOURCE_ID,"Integrity prerequisite failed")
    require(spr["source_attempt"]==SOURCE_ID and spr["coverage_attempt"]==COVERAGE_ID
            and spr["integrity_attempt"]==INTEGRITY_ID,"Spread input mismatch")
    method=ledger.ROOT/"docs"/"QA_CLOCK_METHOD.md"
    a=ledger.start(plan["id"],{"stage":"decision_clock","source_attempt":SOURCE_ID,
        "integrity_attempt":INTEGRITY_ID,"coverage_attempt":COVERAGE_ID,"spread_attempt":SPREAD_ID,
        "method_sha256":digest(method),"plan_sha256":digest(PLAN),"polars":pl.__version__,
        "user_attested_authorization":True})
    out=BASE/a
    out.mkdir(parents=True)
    path=out/"report.json"
    groups=defaultdict(Stats)
    carry=None
    started=time.monotonic()
    try:
        rows=bind_manifest(SOURCE/"manifest.json",records)
        with (out/"hourly.csv").open("w",encoding="utf-8",newline="") as f:
            writer=csv.writer(f)
            writer.writerow(["utc_hour","reference","archive_status","marks","no_prior",
                             "fresh_1s","fresh_5s","fresh_10s","fresh_60s","mean_usd_10s","mean_bps_10s"])
            for i,(day,row) in enumerate(zip(DAYS,rows),1):
                stamps,bids,asks=[],[],[]
                if row["status"]=="saved":
                    tick=SOURCE/str(day.year)/str(day)/"ticks.parquet"
                    require(digest(tick)==row["files"]["ticks.parquet"],"Tick checksum mismatch")
                    df=pl.read_parquet(tick,columns=["timestamp_utc","bid","ask"])
                    require(df.height==row["ticks"],"Tick count mismatch")
                    require(dict(df.schema)=={"timestamp_utc":pl.Datetime("ms","UTC"),"bid":pl.Float64,"ask":pl.Float64},
                            "Tick schema mismatch")
                    stamps=df["timestamp_utc"].cast(pl.Int64).to_list()
                    bids,asks=df["bid"].to_list(),df["ask"].to_list()
                    del df
                hourly=defaultdict(Stats)
                for t,ref,mark,q in day_marks(day,stamps,bids,asks,carry):
                    hourly[(t.hour,ref)].add(mark,q)
                if stamps:
                    carry=(stamps[-1],bids[-1],asks[-1])
                start=datetime.combine(day,datetime.min.time(),UTC)
                for (hour,ref),s in sorted(hourly.items()):
                    t=start+timedelta(hours=hour)
                    lab=labels(t)
                    keys=[("all","all"),("reference",ref),("archive_status",row["status"]),
                          ("year",lab["year"]),("session",lab["session"]),("ny_hour",lab["ny_hour"])]
                    for k in ("year","session","ny_hour"):
                        keys.append((k+"_reference",lab[k]+"|"+ref))
                    for key in keys:
                        groups[key].merge(s)
                    n=s.fresh[10]
                    writer.writerow([t.isoformat(),ref,row["status"],s.marks,s.no_prior,
                                     *(s.fresh[x] for x in AGES),
                                     s.sums["usd"]/n if n else "",s.sums["bps"]/n if n else ""])
                if i%100==0 or i==len(DAYS):
                    print(f"Decision clock {i}/{len(DAYS)} calendar days",flush=True)
        report={"stage":"decision_clock","research_suitability":"inconclusive",
                "source_attempt":SOURCE_ID,"spread_attempt":SPREAD_ID,
                "integrity_attempt":INTEGRITY_ID,"coverage_attempt":COVERAGE_ID,
                "primary_age_seconds":10,"groups":{}}
        for (kind,key),s in sorted(groups.items()):
            report["groups"].setdefault(kind,{})[key]=s.report()
        all_=report["groups"]["all"]["all"]
        require(all_["marks"]==len(DAYS)*1440,"Calendar denominator mismatch")
        for kind,g in report["groups"].items():
            require(sum(x["marks"] for x in g.values())==all_["marks"],"Group denominator mismatch: "+kind)
            for age in map(str,AGES):
                require(sum(x["fresh"][age] for x in g.values())==all_["fresh"][age],"Group freshness mismatch")
        report["quote_weighted_mean_usd"]=spr["all"]["usd"]["mean"]
        report["coverage_residual_inventory"]={}
        for key in ("intraday_inventory","cross_day_inventory","archive_edge_intervals","missing_day_inventory"):
            vals=cov[key]
            report["coverage_residual_inventory"][key]={"intervals":len(vals),
                "outside_reference_seconds":math.fsum(x["outside_reference_schedule_seconds"] for x in vals),
                "outside_reference_over_300s":sum(x["outside_reference_schedule_seconds"]>300 for x in vals)}
        report["limitations"]="Reference schedule provisional; all denominator groups partition calendar, not verified sessions. Residual inventories overlap and must not be summed. Spread at strictly prior fresh mark, not executable cost. No trading eligibility or exclusions."
        report["hourly_sha256"]=digest(out/"hourly.csv")
        report["elapsed_seconds"]=time.monotonic()-started
        write_json(path,report)
        ledger.finish(a,"inconclusive",{"stage":"decision_clock","report_sha256":digest(path),
                      "marks":all_["marks"],"research_suitability":"inconclusive"})
    except BaseException as exc:
        write_json(path,{"status":"error","detail":str(exc)})
        ledger.finish(a,"error",{"report_sha256":digest(path),"error_type":type(exc).__name__})
        raise
    def compact(x):
        return {k:({a:b for a,b in v.items() if a!="histogram"} if isinstance(v,dict) else v)
                for k,v in x.items()}
    g=report["groups"]
    print(json.dumps({"stage":report["stage"],"research_suitability":"inconclusive",
                      "all":compact(all_),"reference":{k:compact(v) for k,v in g["reference"].items()},
                      "open_reference_by_session":{k:compact(v) for k,v in g["session_reference"].items()
                                                   if k.endswith("|open_reference")},
                      "open_reference_by_year":{k:compact(v) for k,v in g["year_reference"].items()
                                                if k.endswith("|open_reference")},
                      "coverage_residual_inventory":report["coverage_residual_inventory"],
                      "elapsed_seconds":report["elapsed_seconds"],"report":str(path)},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--confirm-authorized",action="store_true")
    args=p.parse_args()
    if not args.confirm_authorized:
        p.error("Confirm applicable data-use authorization")
    run()


if __name__=="__main__":
    main()
