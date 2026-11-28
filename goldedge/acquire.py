"""Acquire fixed discovery hours only, with explicit source authorization."""
import argparse
import hashlib
import json
import lzma
import time
from datetime import date
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from . import ledger
from .expanded import calendar, load_plan, coverage
from .screen import data_url, decode, measure, METRICS

ROOT = ledger.ROOT
CACHE = ROOT / "local" / "market003-bi5"
LIMIT = 64 * 1024 * 1024


def sha(data):
    return hashlib.sha256(data).hexdigest()


def obtain(row, cache, download, opener=urlopen):
    url = data_url(row["instrument"], date.fromisoformat(row["date"]), row["hour_utc"])
    path = cache / row["instrument"] / row["date"] / f'{row["hour_utc"]:02}.bi5'
    checksum = path.with_suffix(".sha256")
    if path.exists() or checksum.exists():
        data = path.read_bytes()
        if sha(data) != checksum.read_text(encoding="ascii").strip():
            raise ValueError("Cache checksum mismatch")
        return data, "cache"
    if not download:
        raise FileNotFoundError("Not cached")
    with opener(url, timeout=30) as response:
        data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("Response exceeds configured limit")
    path.parent.mkdir(parents=True, exist_ok=True)
    # Never silently overwrite an existing archive.
    with path.open("xb") as f:
        f.write(data)
    with checksum.open("x", encoding="ascii") as f:
        f.write(sha(data) + "\n")
    return data, "download"


def registered_plan():
    plan = load_plan()
    # The existing calendar is frozen; complete the journal-required fields.
    return {**plan, "question": "Does the fixed four-market sample meet the per-regime/hour coverage gate?",
            "inputs": "448 fixed discovery instrument-hours, 2015–2021, Dukascopy BI5",
            "method": "Archive original bytes and verify SHA-256; existing decoder and unchanged MARKET-001 QA; report matched coverage."}


def run(plan, cache, download, pause=2.0, opener=urlopen, sleeper=time.sleep, checkpoint=lambda rows: None):
    rows = list(calendar(plan))
    stopped = False
    for i, row in enumerate(rows, 1):
        row["url"] = data_url(row["instrument"], date.fromisoformat(row["date"]), row["hour_utc"])
        try:
            # Serial requests, no retry after throttling or temporary service failure.
            data, origin = obtain(row, cache, download and not stopped, opener)
            row.update(sha256=sha(data), bytes=len(data), origin=origin)
            if origin == "download":
                sleeper(pause)
            quotes = decode(data)
            m = measure(quotes, plan["clock"])
            row.update(status="qualified" if m["eligible"] else "qa_failed",
                       eligible=m["eligible"], ticks=m["ticks"],
                       fresh_minutes=m["fresh_minutes"], valid_returns=m["valid_returns"],
                       valid_roundtrips=m["valid_roundtrips"])
        except HTTPError as exc:
            # 404 is a missing hour; any other HTTP error stops network acquisition.
            if exc.code != 404:
                stopped = True
            row.update(status="http_error", eligible=False, http_status=exc.code,
                       retry_after=exc.headers.get("Retry-After") if exc.headers else None)
            sleeper(pause)
        except FileNotFoundError:
            row.update(status="deferred" if stopped else "missing", eligible=False)
        except URLError as exc:
            stopped = True
            row.update(status="network_error", eligible=False, error_type=type(exc).__name__)
        except (OSError, ValueError, EOFError, lzma.LZMAError, OverflowError) as exc:
            row.update(status="invalid", eligible=False, error_type=type(exc).__name__)
        checkpoint(rows)
        if i % 16 == 0 or i == len(rows):
            print(f"Processed {i}/{len(rows)} instrument-hours; network paused={stopped}", flush=True)
    return rows, stopped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--confirm-authorized", action="store_true")
    args = parser.parse_args()
    if args.download and not args.confirm_authorized:
        parser.error("Confirm applicable provider authorization before network acquisition")
    plan = registered_plan()
    list(calendar(plan))
    ledger.register(plan)
    attempt = ledger.start(plan["id"], {"source": "Dukascopy BI5",
                            "download": args.download, "user_attested_authorization": args.confirm_authorized,
                            "request_interval_seconds": 2, "plan_sha256": sha(json.dumps(plan, sort_keys=True).encode())})
    folder = ROOT / "local" / "expanded" / attempt
    folder.mkdir(parents=True)
    manifest = folder / "manifest.json"

    def checkpoint(rows):
        tmp = manifest.with_suffix(".tmp")
        tmp.write_text(json.dumps({"attempt": attempt, "rows": rows}, indent=2), encoding="utf-8")
        tmp.replace(manifest)

    try:
        rows, stopped = run(plan, CACHE, args.download, checkpoint=checkpoint)
        gates = coverage(rows)
        passed = all(g["gate_pass"] for g in gates)
        evidence = {"coverage": gates, "network_paused": stopped, "hours": rows,
                    "manifest_sha256": sha(manifest.read_bytes()), "selection": "undecided"}
        ledger.finish(attempt, "completed" if passed else "inconclusive", evidence)
    except BaseException as exc:
        ledger.finish(attempt, "error", {"error_type": type(exc).__name__,
                      "partial_manifest_sha256": sha(manifest.read_bytes()) if manifest.exists() else None})
        raise
    print(json.dumps({"attempt": attempt, "status": "coverage_gate_pass" if passed else "inconclusive",
                      "network_paused": stopped, "coverage": gates, "manifest": str(manifest)}, indent=2))
    if not passed:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
