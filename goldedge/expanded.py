"""MARKET-003: offline qualification of authorized discovery-hour CSV exports."""
import argparse
import csv
import hashlib
import io
import json
import math
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from uuid import uuid4

from .audit import timestamp
from .ledger import ROOT
from .protocol import DISCOVERY_START, DISCOVERY_END
from .screen import measure

PLAN_FILE = ROOT / "experiments" / "market-expanded.json"
SYMBOLS = ("XAUUSD", "EURUSD", "US500", "US100")


def load_plan():
    return json.loads(PLAN_FILE.read_text(encoding="utf-8"))


def calendar(plan):
    # Fail closed: this module is exclusively for the registered study.
    if (plan["id"] != "MARKET-003" or tuple(plan["universe"]) != SYMBOLS
            or plan["years"] != list(range(2015, 2022))
            or plan["months"] != [2, 5, 8, 11]
            or plan["weekday"] != "Tuesday" or plan["occurrence"] != 2
            or plan["hours_utc"] != [2, 8, 15, 19]):
        raise ValueError("Unexpected MARKET-003 calendar")
    for year in plan["years"]:
        regime = "pre_pandemic" if year <= 2019 else "pandemic_recovery"
        for month in plan["months"]:
            first = date(year, month, 1)
            day = first + timedelta(days=(1 - first.weekday()) % 7 + 7)
            if not DISCOVERY_START.date() <= day < DISCOVERY_END.date():
                raise ValueError("Outside discovery partition")
            for hour in plan["hours_utc"]:
                for symbol in SYMBOLS:
                    yield {"date": day.isoformat(), "hour_utc": hour,
                           "regime": regime, "instrument": symbol,
                           "file": f"{symbol}/{day.isoformat()}/{hour:02}.csv"}


def read_hour(payload, day, hour):
    start = datetime.combine(day, time(hour), tzinfo=UTC)
    if not DISCOVERY_START <= start < DISCOVERY_END:
        raise ValueError("Outside discovery partition")
    end = start + timedelta(hours=1)
    reader = csv.DictReader(io.StringIO(payload.decode("utf-8-sig"), newline=""))
    names = reader.fieldnames or []
    keys = ("timestamp_utc", "bid", "ask")
    if len(set(names)) != len(names) or not set(keys).issubset(names):
        raise ValueError("Expected unique timestamp_utc,bid,ask columns")
    quotes = []
    previous = -1
    for row in reader:
        if None in row or any(row[key] is None for key in keys):
            raise ValueError("Malformed CSV row")
        stamp = timestamp(row["timestamp_utc"], True)
        if not start <= stamp < end:
            raise ValueError("Quote outside scheduled UTC hour")
        delta = stamp - start
        if delta.microseconds % 1000:
            raise ValueError("Sub-millisecond timestamp; register a suitable adapter")
        ms = delta.seconds * 1000 + delta.microseconds // 1000
        bid, ask = float(row["bid"]), float(row["ask"])
        if not (math.isfinite(bid) and math.isfinite(ask) and 0 < bid <= ask):
            raise ValueError("Invalid bid/ask")
        if ms < previous:
            raise ValueError("Backward timestamp")
        quotes.append((ms, bid, ask))
        previous = ms
    if not quotes:
        raise ValueError("Empty quote stream")
    return quotes


def source_metadata(folder):
    meta = json.loads((folder / "source.json").read_text(encoding="utf-8-sig"))
    for key in ("provider", "permission_reference", "export_method", "conversion_notes"):
        if not isinstance(meta.get(key), str) or not meta[key].strip():
            raise ValueError(f"Missing source metadata: {key}")
    if meta.get("authorized_for_intended_use") is not True:
        raise ValueError("Document permission before importing data")
    if meta.get("timezone") != "UTC" or set(meta.get("symbols", {})) != set(SYMBOLS):
        raise ValueError("UTC and all four source symbol mappings required")
    for symbol in SYMBOLS:
        if not isinstance(meta["symbols"][symbol], str) or not meta["symbols"][symbol].strip():
            raise ValueError("Missing provider symbol mapping")
    return meta


def coverage(rows):
    groups = {}
    for row in rows:
        key = (row["regime"], row["hour_utc"])
        days = groups.setdefault(key, {})
        days.setdefault(row["date"], set())
        if row.get("eligible") is True:
            days[row["date"]].add(row["instrument"])
    result = []
    for (regime, hour), days in sorted(groups.items()):
        common = sum(s == set(SYMBOLS) for s in days.values())
        result.append({"regime": regime, "hour_utc": hour,
                       "planned_dates": len(days), "common_dates": common,
                       "gate_pass": 5 * common >= 3 * len(days)})
    return result


def save_verified(payload, digest, folder):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{digest}.csv"
    try:
        with path.open("xb") as handle:
            handle.write(payload)
    except FileExistsError:
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Archived input checksum mismatch")


def qualify(folder, output, plan):
    rows = list(calendar(plan))  # Validate all boundaries before opening inputs.
    meta = source_metadata(folder)
    output.mkdir(parents=True, exist_ok=True)
    run = output / f"MARKET-003-{uuid4().hex}"
    run.mkdir()
    manifest = run / "manifest.json"
    report = {"plan": plan["id"], "plan_sha256": hashlib.sha256(
        PLAN_FILE.read_bytes()).hexdigest(), "source": meta,
        "started_utc": datetime.now(UTC).isoformat(),
        "status": "in_progress", "rows": rows}

    def checkpoint():
        tmp = manifest.with_suffix(".tmp")
        tmp.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n",
                       encoding="utf-8")
        tmp.replace(manifest)

    checkpoint()
    try:
        for row in rows:
            path = folder / row["file"]
            try:
                payload = path.read_bytes()
                digest = hashlib.sha256(payload).hexdigest()
                row.update(sha256=digest, bytes=len(payload))
                quotes = read_hour(payload, date.fromisoformat(row["date"]),
                                   row["hour_utc"])
                save_verified(payload, digest, run / "inputs")
                metrics = measure(quotes, plan["clock"])
                row.update(status="qualified" if metrics["eligible"] else "qa_failed",
                           eligible=metrics["eligible"], ticks=metrics["ticks"],
                           fresh_minutes=metrics["fresh_minutes"],
                           valid_returns=metrics["valid_returns"],
                           valid_roundtrips=metrics["valid_roundtrips"])
            except FileNotFoundError:
                row.update(status="missing", eligible=False)
            except (OSError, ValueError, OverflowError) as exc:
                row.update(status="invalid", eligible=False,
                           error_type=type(exc).__name__)
            checkpoint()
        report["coverage"] = coverage(rows)
        report["status"] = ("coverage_gate_pass" if all(
            item["gate_pass"] for item in report["coverage"]) else "inconclusive")
    except BaseException:
        report["status"] = "aborted"
        raise
    finally:
        report["finished_utc"] = datetime.now(UTC).isoformat()
        checkpoint()
    return report, manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualify", type=Path,
                        help="Local directory of authorized UTC hourly CSVs")
    args = parser.parse_args()
    plan = load_plan()
    rows = list(calendar(plan))
    if args.qualify is None:
        print(json.dumps({"plan": plan["id"], "mode": "calendar_only",
                          "scheduled_dates": len({r["date"] for r in rows}),
                          "instrument_hours": len(rows),
                          "regimes": coverage(rows),
                          "market_data_read": False}, indent=2))
        return
    report, path = qualify(args.qualify, ROOT / "local" / "expanded", plan)
    print(json.dumps({"status": report["status"], "coverage": report["coverage"],
                      "manifest": str(path)}, indent=2))
    if report["status"] != "coverage_gate_pass":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
