"""Retrospective timestamp-only review of HYP-COV-001; no requalification."""
import argparse
import csv
import json
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import date
from uuid import uuid4
from . import ledger
from .continuous_full import digest, write_json
from .data_qa import require
from .discovery_replay import DiscoveryArchive
from .hyp_cov import BASE, HOLD, LATENCY, WINDOW, stamps_for_day

ATTEMPT="76974c53-1741-4e0b-a82b-6e412aab430e"
REPORT_SHA="f6fd036a57bdfa9429d7cbea1ebce617c989440eb746afcc7c43ac4fef7946c3"
SLOTS_SHA="fe411bd2c4928eaaadd5a89c3e8e4b2927ece53db0d41b65077ddc23c02658e0"


def delayed_exit(stamps,entry):
    ready=entry+HOLD+LATENCY
    i=bisect_left(stamps,ready)
    if i==len(stamps):
        return None,"no_later_same_day_quote"
    delay=stamps[i]-ready
    require(delay>WINDOW,"Original missing-exit classification inconsistent")
    for limit,label in [(10000,"over_5_to_10s"),(30000,"over_10_to_30s"),
                        (60000,"over_30_to_60s"),(300000,"over_60_to_300s")]:
        if delay<=limit:
            return delay,label
    return delay,"over_300s"


def run():
    folder=BASE/ATTEMPT
    report=folder/"report.json"
    slots=folder/"slots.csv"
    require(digest(report)==REPORT_SHA and digest(slots)==SLOTS_SHA,"Original artifact hash mismatch")
    matches=[r for r in ledger.history() if r["plan"]=="HYP-COV-001" and
             r["attempt"]==ATTEMPT and r["status"]=="inconclusive"]
    require(len(matches)==1 and matches[0]["evidence"]["report_sha256"]==REPORT_SHA
            and matches[0]["evidence"]["slots_sha256"]==SLOTS_SHA,"Ledger binding mismatch")
    data=json.loads(report.read_text(encoding="utf-8"))
    require(data["status"]=="inconclusive" and data["slots_sha256"]==SLOTS_SHA,"Source report mismatch")
    archive=DiscoveryArchive()
    grouped=defaultdict(list)
    no_prior=Counter()
    with slots.open(encoding="utf-8",newline="") as f:
        for row in csv.DictReader(f):
            if row["age_seconds"]!="10":
                continue
            if row["reason"]=="no_prior_endpoint":
                no_prior[row["date_ny"]]+=1
            elif row["reason"]=="joint_ready" and row["exit_available"]=="False":
                grouped[row["date_ny"]].append(row)
    require(sum(no_prior.values())==252 and sum(map(len,grouped.values()))==250,"Failure inventory mismatch")
    results=[]
    counts=defaultdict(Counter)
    for d,rows in sorted(grouped.items()):
        status,stamps,_=stamps_for_day(archive,date.fromisoformat(d))
        require(status=="saved","Entry on missing day")
        for row in rows:
            entry=int(row["entry_ms"])
            i=bisect_left(stamps,entry)
            require(i<len(stamps) and stamps[i]==entry,"Original entry absent")
            delay,label=delayed_exit(stamps,entry)
            results.append({"date":d,"decision_utc":row["decision_utc"],"entry_ms":entry,
                            "delay_after_ready_ms":delay,"category":label})
            counts["all"][label]+=1
            counts[d[:4]][label]+=1
    require(len(results)==250,"Review count mismatch")
    out=folder/"reviews"/str(uuid4())
    out.mkdir(parents=True)
    result={"status":"descriptive_review_only","parent_attempt":ATTEMPT,
            "original_gate":"inconclusive","parent_report_sha256":REPORT_SHA,
            "parent_slots_sha256":SLOTS_SHA,"code_sha256":ledger.code_hash(),
            "no_prior_by_date":dict(sorted(no_prior.items())),
            "affected_exit_dates":len(grouped),"delay_counts":{k:dict(v) for k,v in counts.items()},
            "longest_observed_delay_ms":max((r["delay_after_ready_ms"] for r in results
                                           if r["delay_after_ready_ms"] is not None),default=None),
            "details":results,"limitations":"Same UTC date only; no later quote is censored, not a fill. Delay measured after modeled exit readiness. No cause attribution, price movement, P&L or revised gate."}
    path=out/"report.json"
    write_json(path,result)
    print(json.dumps({**{k:v for k,v in result.items() if k!="details"},
                      "report":str(path),"report_sha256":digest(path)},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--confirm-authorized",action="store_true")
    if not p.parse_args().confirm_authorized:
        p.error("Confirm private data-use authorization")
    run()


if __name__=="__main__":
    main()
