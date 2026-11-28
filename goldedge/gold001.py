"""GOLD-001: independent discovery-date coverage, not strategy analysis."""
import argparse
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

from . import ledger
from .acquire import registered_plan
from .expanded import read_hour
from .jforex_bulk import verify as verify_market
from .screen import measure

ROOT = ledger.ROOT
PLAN = ROOT / "experiments" / "gold001.json"
CACHE = ROOT / "local" / "gold001"
CLOCK = {"latency_ms":250,"max_wait_ms":5000,"max_age_ms":10000}


def calendar(plan):
    if (plan["id"], plan["years"], plan["months"], plan["weekday"],
        plan["occurrence"], plan["hours_utc"], plan["clock"]) != (
        "GOLD-001", list(range(2015,2022)), [1,4,7,10], "Wednesday", 3,
        [2,8,15,19], CLOCK):
        raise ValueError("Unexpected GOLD-001 protocol")
    for year in plan["years"]:
        for month in plan["months"]:
            first = date(year, month, 1)
            day = first + timedelta(days=(2-first.weekday())%7+14)
            for hour in plan["hours_utc"]:
                yield {"date":day.isoformat(),"hour_utc":hour,
                       "regime":"pre_pandemic" if year<=2019 else "pandemic_recovery",
                       "instrument":"XAUUSD","file":f"XAUUSD/{day}/{hour:02}.csv"}


def coverage(rows):
    groups = {}
    for row in rows:
        groups.setdefault((row["regime"],row["hour_utc"]),[]).append(row)
    out=[]
    for (regime,hour),group in sorted(groups.items()):
        count=sum(r.get("eligible") is True for r in group)
        out.append({"regime":regime,"hour_utc":hour,"planned_dates":len(group),
                    "qualified":count,"gate_pass":5*count>=3*len(group)})
    return out


def record_market(path):
    payload=path.read_bytes()
    m=json.loads(payload)
    if m["plan"]!="MARKET-003" or m["status"]!="inconclusive" or len(m["rows"])!=448:
        raise ValueError("Unexpected MARKET-003 manifest")
    plan=registered_plan()
    from .expanded import calendar as market_calendar, coverage as market_coverage
    expected={(r["file"],r["regime"],r["hour_utc"],r["date"],r["instrument"]) for r in market_calendar(plan)}
    actual={(r["file"],r["regime"],r["hour_utc"],r["date"],r["instrument"]) for r in m["rows"]}
    if expected!=actual or m["coverage"]!=market_coverage(m["rows"]):
        raise ValueError("Manifest calendar or coverage mismatch")
    digest=hashlib.sha256(payload).hexdigest()
    ledger.register(plan)
    for entry in ledger.history():
        if entry["plan"]=="MARKET-003" and (entry.get("evidence") or {}).get("manifest_sha256")==digest:
            print("Already recorded:",entry["attempt"])
            return
    a=ledger.start("MARKET-003",{"source":"Dukascopy embedded JForex","retrospective_import":True,
                                "note":"Code hash is registration-time code, not original execution hash"})
    from collections import Counter
    counts=Counter((r["instrument"],r["status"]) for r in m["rows"])
    ledger.finish(a,"inconclusive",{"manifest_sha256":digest,"coverage":m["coverage"],
        "original_started_utc":m["started_utc"],"original_finished_utc":m["finished_utc"],
        "counts":[{"instrument":k[0],"status":k[1],"count":v} for k,v in sorted(counts.items())],
        "selection":"No combined pass; exploratory gold prioritization only"})
    print("MARKET-003 recorded:",a)


def qualify(plan):
    rows=list(calendar(plan))
    a=ledger.start(plan["id"],{"source":"Dukascopy embedded JForex","user_attested_authorization":True,
                              "plan_sha256":hashlib.sha256(PLAN.read_bytes()).hexdigest()})
    run=ROOT/"local"/"gold001-results"/a
    run.mkdir(parents=True)
    manifest=run/"manifest.json"
    def checkpoint(status):
        temp=manifest.with_suffix(".tmp")
        temp.write_text(json.dumps({"plan":plan["id"],"status":status,"rows":rows,
                                   "coverage":coverage(rows)},indent=2),encoding="utf-8")
        temp.replace(manifest)
    try:
        for row in rows:
            path=CACHE/row["file"]
            checksum=path.with_suffix(".sha256")
            marker=path.with_suffix(".empty")
            if not path.exists() and not checksum.exists():
                row.update(status="missing",eligible=False)
            else:
                if marker.exists() or not path.is_file() or not checksum.is_file():
                    raise ValueError("Incomplete/conflicting archive: "+row["file"])
                payload=path.read_bytes()
                sha=hashlib.sha256(payload).hexdigest()
                if sha!=checksum.read_text(encoding="ascii").strip():
                    raise ValueError("Checksum mismatch: "+row["file"])
                row["sha256"]=sha
                try:
                    metrics=measure(read_hour(payload,date.fromisoformat(row["date"]),row["hour_utc"]),CLOCK)
                    row.update(status="qualified" if metrics["eligible"] else "qa_failed",
                               **{k:metrics[k] for k in ("eligible","ticks","fresh_minutes","valid_returns","valid_roundtrips")})
                except (ValueError,OverflowError) as exc:
                    row.update(status="invalid",eligible=False,error_type=type(exc).__name__)
            checkpoint("in_progress")
        gates=coverage(rows)
        passed=all(g["gate_pass"] for g in gates)
        status="coverage_gate_pass" if passed else "inconclusive"
        checkpoint(status)
        ledger.finish(a,"completed" if passed else "inconclusive",{
            "manifest_sha256":hashlib.sha256(manifest.read_bytes()).hexdigest(),
            "coverage":gates,"selection":"no strategy selected"})
    except BaseException as exc:
        ledger.finish(a,"error",{"error_type":type(exc).__name__})
        raise
    print(json.dumps({"status":status,"coverage":gates,"manifest":str(manifest)},indent=2))
    if not passed:
        raise SystemExit(2)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record-market",type=Path)
    parser.add_argument("--register",action="store_true")
    parser.add_argument("--qualify",action="store_true")
    parser.add_argument("--confirm-authorized",action="store_true")
    args=parser.parse_args()
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    rows=list(calendar(plan))
    if args.record_market:
        record_market(args.record_market)
    if args.register:
        ledger.register(plan)
        print("GOLD-001 registered:",len(rows),"planned hours")
    if args.qualify:
        if not args.confirm_authorized:
            parser.error("Confirm provider authorization first")
        if not any(e["plan"]==plan["id"] and e["spec"]==plan for e in ledger.history()):
            parser.error("Register GOLD-001 before acquisition")
        qualify(plan)
    if not (args.record_market or args.register or args.qualify):
        print(json.dumps({"plan":plan["id"],"hours":len(rows),"coverage":coverage(rows)},indent=2))


if __name__=="__main__":
    main()
