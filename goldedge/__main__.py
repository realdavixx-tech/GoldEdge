import argparse
from datetime import date
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

from . import ledger
from .audit import archive, inspect
from .instruments import MARKETS
from .screen import run_screen
from .protocol import folds
from .risk import Day, breach_simulation

ROOT = ledger.ROOT


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def show(obj):
    print(json.dumps(obj, indent=2, sort_keys=True))


def tracked(plan, inputs, work, db=ledger.DB):
    ledger.register(plan, db)
    attempt = ledger.start(plan["id"], inputs, db)
    evidence = {}
    try:
        status = work(evidence) or "completed"
    except Exception as exc:
        ledger.finish(attempt, "error", {**evidence, "error": str(exc)}, db)
        raise
    ledger.finish(attempt, status, evidence, db)
    show({"attempt": attempt, "status":status, **{k:v for k,v in evidence.items() if k != "hours"}})


def audit(args):
    if args.source == "dukascopy" and args.instrument is None:
        raise ValueError("supply --instrument for a historical CSV")
    plan_name = "market-csv" if args.source == "dukascopy" else "synthetic-audit"
    plan = read_json(ROOT / "experiments" / (plan_name + ".json"))
    if args.day.isoformat() != plan["day"]:
        raise ValueError("day differs from preregistered engineering pilot")
    def work(evidence, raw):
        key, copy = archive(args.csv, raw)
        evidence.update({"sha256": key, "bytes": copy.stat().st_size})
        evidence["quality"] = inspect(copy, args.day, args.instrument)
    inputs = {"filename": args.csv.name, "declared_source": args.source,
              "symbol": args.instrument or "synthetic fixture", "utc_day": str(args.day)}
    if args.source == "synthetic":
        workspace = ROOT / "local" / "workspace"
        workspace.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=workspace) as folder:
            temp = Path(folder)
            tracked(plan, inputs, lambda e: work(e, temp / "raw"), temp / "registry.sqlite3")
    else:
        tracked(plan, inputs, lambda e: work(e, ROOT / "local" / "raw"))


def smoke():
    plan = read_json(ROOT / "experiments/synthetic-risk.json")
    def work(evidence):
        days = [Day(*pair) for pair in plan["close_trough_cents"]]
        evidence["synthetic_only"] = breach_simulation(days, **plan["simulation"])
    workspace = ROOT / "local" / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=workspace) as folder:
        tracked(plan, {"data": "inline synthetic paths in registered plan"}, work,
                Path(folder) / "registry.sqlite3")


def main():
    parser = argparse.ArgumentParser(description="GoldEdge offline research workspace")
    cmd = parser.add_subparsers(dest="action", required=True)
    cmd.add_parser("smoke")
    cmd.add_parser("folds")
    cmd.add_parser("history")
    cmd.add_parser("markets")
    pairs = cmd.add_parser("paired-costs")
    pairs.add_argument("--attempt", help="MARKET-001 attempt UUID; defaults to the released snapshot")
    screen = cmd.add_parser("screen")
    screen.add_argument("study", choices=("pilot","sample"))
    screen.add_argument("--download", action="store_true", help="fetch missing discovery hours from Dukascopy")
    add = cmd.add_parser("register")
    add.add_argument("plan", type=Path)
    begin = cmd.add_parser("start")
    begin.add_argument("plan_id")
    begin.add_argument("metadata", type=Path)
    end = cmd.add_parser("finish")
    end.add_argument("attempt")
    end.add_argument("status", choices=("accepted","rejected","inconclusive","error","completed"))
    end.add_argument("evidence", type=Path)
    check = cmd.add_parser("audit")
    check.add_argument("csv", type=Path)
    check.add_argument("--source", required=True, choices=("dukascopy", "synthetic"))
    check.add_argument("--instrument", choices=tuple(MARKETS))
    check.add_argument("--day", type=date.fromisoformat, default=date(2019, 6, 4))
    args = parser.parse_args()
    if args.action == "audit":
        audit(args)
    elif args.action == "paired-costs":
        from .inference import paired_costs
        from .screen import schedule
        from hashlib import sha256
        plan = read_json(ROOT/"experiments"/"paired-cost.json")
        source = ROOT/"experiments"/"results"/"MARKET-001.json"
        design = read_json(ROOT/"experiments"/"market-screen.json")
        days = [str(day) for day, _ in schedule(design)]
        if args.attempt:
            runs = [r for r in ledger.history() if r["attempt"] == args.attempt and r["plan"] == design["id"]]
            if len(runs) != 1 or runs[0]["status"] not in ("completed","inconclusive"):
                raise ValueError("expected a completed or inconclusive MARKET-001 attempt")
            data = runs[0]["evidence"]
            meta = {"source_attempt":args.attempt}
        else:
            data = read_json(source)
            meta = {"screen_sha256":sha256(source.read_bytes()).hexdigest()}
        def work(evidence):
            evidence["comparisons"] = paired_costs(data, days, design["universe"])
            return "completed" if all(r["complete_blocks"] >= 6 for r in evidence["comparisons"].values()) else "inconclusive"
        tracked(plan, meta, work)
    elif args.action == "markets":
        show(MARKETS)
    elif args.action == "screen":
        plan_name = "market-pilot" if args.study == "pilot" else "market-screen"
        plan = read_json(ROOT/"experiments"/(plan_name+".json"))
        tracked(plan, {"source":"Dukascopy", "universe":plan["universe"]},
                lambda evidence: run_screen(plan, ROOT/"local"/"ticks", args.download, evidence))
    elif args.action == "smoke":
        smoke()
    elif args.action == "folds":
        show([{"train_from": a.isoformat(), "test_from": b.isoformat(), "test_until": c.isoformat()}
              for a,b,c in folds()])
    elif args.action == "history":
        show(list(ledger.history()))
    elif args.action == "register":
        ledger.register(read_json(args.plan))
        print("Registered")
    elif args.action == "start":
        print(ledger.start(args.plan_id, read_json(args.metadata)))
    elif args.action == "finish":
        ledger.finish(args.attempt, args.status, read_json(args.evidence))
        print("Recorded")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sqlite3.Error) as exc:
        sys.exit(str(exc))
