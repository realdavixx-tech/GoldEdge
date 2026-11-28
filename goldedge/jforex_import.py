"""Offline JForex UTC CSV adapter for MARKET-003; no network or trading."""
import argparse
import csv
import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from decimal import Decimal, InvalidOperation
from tempfile import TemporaryDirectory
from .expanded import calendar, load_plan
from .ledger import ROOT
from .protocol import DISCOVERY_START, DISCOVERY_END

# Index aliases must be confirmed against the JForex export UI before use.
NAMES = {"XAUUSD": "XAUUSD", "EURUSD": "EURUSD",
         "USA500IDXUSD": "US500", "USATECHIDXUSD": "US100"}
HEADER = ["Time (UTC)", "Ask", "Bid", "AskVolume", "BidVolume"]


def convert(source, destination, plan):
    match = re.fullmatch(r"([A-Z0-9]+)_Ticks_(\d{4}\.\d{2}\.\d{2})_(\d{4}\.\d{2}\.\d{2})\.csv", source.name)
    if not match or match[1] not in NAMES:
        raise ValueError("Unrecognized JForex filename; confirm exact source symbol")
    symbol = NAMES[match[1]]
    lower, upper = (datetime.strptime(v, "%Y.%m.%d").replace(tzinfo=UTC)
                    for v in match.groups()[1:])
    if not DISCOVERY_START <= lower <= upper < DISCOVERY_END:
        raise ValueError("Filename range outside discovery partition")
    targets = {(r["date"], r["hour_utc"]): r["file"] for r in calendar(plan)
               if r["instrument"] == symbol}
    digest = hashlib.sha256()
    with source.open("rb") as handle:
        digest.update(handle.read())
    counts = {}
    total = 0
    previous = None
    with TemporaryDirectory() as tmp:
        staging = Path(tmp)
        active = None
        out = None
        try:
            with source.open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                if reader.fieldnames != HEADER:
                    raise ValueError("Expected exact UTC JForex tick header")
                for row in reader:
                    if None in row or any(row[k] is None for k in HEADER):
                        raise ValueError("Malformed row")
                    stamp = datetime.strptime(row[HEADER[0]], "%Y.%m.%d %H:%M:%S.%f").replace(tzinfo=UTC)
                    if not DISCOVERY_START <= stamp < DISCOVERY_END:
                        raise ValueError("Row outside discovery partition")
                    if not lower.date() <= stamp.date() <= upper.date():
                        raise ValueError("Row outside filename dates")
                    if stamp.microsecond % 1000 or (previous is not None and stamp < previous):
                        raise ValueError("Invalid timestamp precision or ordering")
                    previous = stamp
                    try:
                        bid, ask = Decimal(row["Bid"]), Decimal(row["Ask"])
                        if not (bid.is_finite() and ask.is_finite() and 0 < bid <= ask):
                            raise ValueError("Invalid quote")
                    except InvalidOperation as exc:
                        raise ValueError("Invalid decimal quote") from exc
                    total += 1
                    key = (stamp.date().isoformat(), stamp.hour)
                    if key not in targets:
                        continue
                    if active != key:
                        if out is not None:
                            out.close()
                        path = staging / targets[key]
                        path.parent.mkdir(parents=True, exist_ok=True)
                        out = path.open("x", encoding="utf-8", newline="")
                        writer = csv.writer(out)
                        writer.writerow(["timestamp_utc", "bid", "ask"])
                        active = key
                    writer.writerow([stamp.isoformat(timespec="milliseconds"), str(bid), str(ask)])
                    counts[key] = counts.get(key, 0) + 1
        finally:
            if out is not None:
                out.close()
        if not total:
            raise ValueError("Empty export")
        files = []
        # Check every destination before publishing any new file.
        for file in sorted(staging.rglob("*.csv")):
            rel = file.relative_to(staging)
            dest = destination / rel
            payload = file.read_bytes()
            if dest.exists() and dest.read_bytes() != payload:
                raise ValueError(f"Conflicting staged file: {rel}")
            files.append((dest, payload, rel.as_posix()))
        for dest, payload, rel in files:
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                with dest.open("xb") as handle:
                    handle.write(payload)
        return {"source": source.name, "sha256": digest.hexdigest(),
                "rows": total, "staged_rows": sum(counts.values()),
                "hours": [{"file": rel, "sha256": hashlib.sha256(payload).hexdigest()}
                          for _, payload, rel in files]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    destination = ROOT / "local" / "jforex-staged"
    report = convert(args.file, destination, load_plan())
    # Original export stays untouched. Separate audit per invocation.
    from uuid import uuid4
    log = destination / "import-reports" / f"{uuid4().hex}.json"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    print(json.dumps(report, indent=2))
    print(f"Report: {log}")


if __name__ == "__main__":
    main()
