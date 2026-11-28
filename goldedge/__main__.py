import argparse
from datetime import date
import json
from pathlib import Path
import sqlite3
import sys

from . import ledger
from .audit import archive, inspect
from .protocol import folds
from .risk import Day, breach_simulation

ROOT = ledger.ROOT


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def show(obj):
    print(json.dumps(obj, indent=2, sort_keys=True))


def tracked(plan, inputs, work):
    ledger.register(plan)
    attempt = ledger.start(plan["id"], inputs)
    evidence = {}
    try:
        work(evidence)
    except Exception as exc:
        ledger.finish(attempt, "error", {**evidence, "error": str(exc)})
        raise
    ledger.finish(attempt, "completed", evidence)
    show({"attempt": attempt, **evidence})


def audit(args):
    plan_name = "pilot" if args.source == "dukascopy" else "synthetic-audit"
    plan = read_json(ROOT / "experiments" / (plan_name + ".json"))
    if args.day.isoformat() != plan["day"]:
        raise ValueError("day differs from preregistered engineering pilot")
    def work(evidence):
        key, copy = archive(args.csv, ROOT / "local" / "raw")
        evidence.update({"sha256": key, "bytes": copy.stat().st_size})
        evidence["quality"] = inspect(copy, args.day)
    tracked(plan, {"filename": args.csv.name, "declared_source": args.source,
                   "symbol": "XAUUSD", "utc_day": str(args.day)}, work)


def smoke():
    plan = read_json(ROOT / "experiments/synthetic-risk.json")
    def work(evidence):
        days = [Day(*pair) for pair in plan["close_trough_cents"]]
        evidence["synthetic_only"] = breach_simulation(days, **plan["simulation"])
    tracked(plan, {"data": "inline synthetic paths in registered plan"}, work)


def main():
    parser = argparse.ArgumentParser(description="GoldEdge offline research workspace")
    cmd = parser.add_subparsers(dest="action", required=True)
    cmd.add_parser("smoke")
    cmd.add_parser("folds")
    cmd.add_parser("history")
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
    check.add_argument("--day", type=date.fromisoformat, default=date(2019, 6, 4))
    args = parser.parse_args()
    if args.action == "audit":
        audit(args)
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
