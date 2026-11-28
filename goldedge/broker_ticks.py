"""Preregistered engineering pilot only. No trading or price analysis."""
import argparse
import hashlib
import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from .broker_snapshot import SYMBOLS, checked_account, utc_now

START = datetime(2027, 1, 4, 15, tzinfo=timezone.utc)
END = START + timedelta(hours=1)
EARLIEST = END + timedelta(minutes=5)
LATEST = END + timedelta(days=2)
REQUIRED = {"time", "time_msc", "bid", "ask", "flags"}
PLAN = "BROKER-PILOT-001"


def eligible(now):
    return now.tzinfo is not None and EARLIEST <= now <= LATEST


def quality(rows, start=START, end=END):
    """Diagnostics only; retain every returned row including endpoint ties."""
    lo, hi = int(start.timestamp() * 1000), int(end.timestamp() * 1000)
    result = dict(rows=0, in_window=0, end_boundary=0, outside=0,
                  invalid_quotes=0, clock_mismatch=0, backward=0, ties=0,
                  max_valid_quote_gap_ms=None, valid_quotes=0)
    previous = previous_valid = None
    for row in rows:
        result["rows"] += 1
        t = int(row["time_msc"])
        if t // 1000 != int(row["time"]):
            result["clock_mismatch"] += 1
        if previous is not None:
            result["backward"] += int(t < previous)
            result["ties"] += int(t == previous)
        previous = t
        b, a = float(row["bid"]), float(row["ask"])
        valid = math.isfinite(b) and math.isfinite(a) and 0 < b <= a
        result["invalid_quotes"] += int(not valid)
        if t == hi:
            result["end_boundary"] += 1
        elif not lo <= t < hi:
            result["outside"] += 1
        else:
            result["in_window"] += 1
            if valid:
                result["valid_quotes"] += 1
                gap = t - (lo if previous_valid is None else previous_valid)
                result["max_valid_quote_gap_ms"] = max(
                    result["max_valid_quote_gap_ms"] or 0, gap)
                previous_valid = t
    if previous_valid is not None:
        result["max_valid_quote_gap_ms"] = max(
            result["max_valid_quote_gap_ms"] or 0, hi - previous_valid)
    result["engineering_gate"] = (
        result["valid_quotes"] > 0 and not any(result[k] for k in
        ("outside", "invalid_quotes", "clock_mismatch", "backward")))
    return result


def identity(api, login):
    account, terminal = checked_account(api)
    if account.login != login:
        raise RuntimeError("Account switched during capture")
    return terminal


def write_manifest(path, manifest):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def capture(api, np, root):
    now = datetime.now(timezone.utc)
    if not eligible(now):
        raise RuntimeError("Outside registered 2027 pilot acquisition window")
    account, terminal = checked_account(api)
    root.mkdir(parents=True, exist_ok=True)
    run = root / f"{PLAN}-{uuid4().hex}"
    run.mkdir()
    path = run / "manifest.json"
    manifest = {"plan": PLAN, "start_utc": START.isoformat(),
                "end_utc_exclusive": END.isoformat(), "started_utc": utc_now(),
                "status": "in_progress", "server": account.server,
                "currency": account.currency, "terminal_build": terminal.build,
                "mt5_version": api.__version__, "numpy_version": np.__version__,
                "python_version": sys.version.split()[0],
                "symbols": {k: {"symbol": v, "status": "not_attempted"}
                            for k, v in SYMBOLS.items()}}
    write_manifest(path, manifest)
    try:
        for canonical, symbol in SYMBOLS.items():
            identity(api, account.login)
            entry = manifest["symbols"][canonical]
            entry.update(status="requested", requested_utc=utc_now())
            write_manifest(path, manifest)
            if not api.symbol_select(symbol, True):
                entry.update(status="select_failed")
                write_manifest(path, manifest)
                continue
            ticks = api.copy_ticks_range(symbol, START, END, api.COPY_TICKS_ALL)
            error_code = api.last_error()[0] if ticks is None else None
            identity(api, account.login)
            if ticks is None:
                entry.update(status="api_error", error_code=error_code)
            else:
                file = run / f"{canonical}.npy"
                with file.open("xb") as handle:
                    np.save(handle, ticks, allow_pickle=False)
                with file.open("rb") as handle:
                    digest = hashlib.file_digest(handle, "sha256").hexdigest()
                entry.update(file=file.name, sha256=digest,
                             fields=list(ticks.dtype.names or ()),
                             status="archived")
                if not REQUIRED.issubset(ticks.dtype.names or ()):
                    entry.update(status="invalid_schema")
                else:
                    entry["qa"] = quality(ticks)
            entry["finished_utc"] = utc_now()
            write_manifest(path, manifest)
        manifest["status"] = ("engineering_pass" if all(
            e.get("qa", {}).get("engineering_gate", False)
            for e in manifest["symbols"].values()) else "incomplete_or_failed")
    except BaseException:
        manifest["status"] = "aborted"
        raise
    finally:
        manifest["finished_utc"] = utc_now()
        write_manifest(path, manifest)
    return manifest, path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true",
                        help="Capture only the registered 2027 pilot window")
    args = parser.parse_args()
    if args.capture and not eligible(datetime.now(timezone.utc)):
        parser.error("Capture unavailable until 2027-01-04 16:05 UTC; closes 2027-01-06 16:00 UTC")
    import MetaTrader5 as api
    import numpy as np
    if not api.initialize():
        raise SystemExit("Open the connected FTMO demo terminal")
    try:
        account, terminal = checked_account(api)
        if not args.capture:
            print(json.dumps({"plan": PLAN, "mode": "preflight_only",
                              "server": account.server,
                              "terminal_build": terminal.build,
                              "symbols": {k: api.symbol_info(v) is not None
                                          for k, v in SYMBOLS.items()},
                              "market_data_requested": False,
                              "capture_earliest_utc": EARLIEST.isoformat(),
                              "capture_latest_utc": LATEST.isoformat()}, indent=2))
            return
        result, path = capture(api, np, Path(__file__).resolve().parents[1]
                               / "local" / "broker" / "ticks")
        print(json.dumps(result, indent=2))
        print(f"Saved locally: {path}")
        if result["status"] != "engineering_pass":
            raise SystemExit(2)
    finally:
        api.shutdown()


if __name__ == "__main__":
    main()
