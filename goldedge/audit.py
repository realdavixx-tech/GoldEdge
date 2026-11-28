"""Read one unmodified UTC Dukascopy CSV or the canonical synthetic fixture."""
import csv
import hashlib
import os
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import NamedTemporaryFile

from .protocol import DISCOVERY_END, DISCOVERY_START
from .risk import Quote


def archive(source, raw):
    """Snapshot in one pass, keyed by digest. Never alter the supplied export."""
    raw.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    with NamedTemporaryFile(dir=raw, delete=False) as tmp:
        tmp_path = Path(tmp.name)
        try:
            with source.open("rb") as stream:
                while chunk := stream.read(1024 * 1024):
                    digest.update(chunk)
                    tmp.write(chunk)
        except BaseException:
            tmp.close()
            tmp_path.unlink(missing_ok=True)
            raise
    key = digest.hexdigest()
    dest = raw / (key + ".csv")
    try:
        if dest.exists():
            with dest.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != key:
                    raise ValueError("stored raw file has changed")
        else:
            os.replace(tmp_path, dest)
    finally:
        tmp_path.unlink(missing_ok=True)
    return key, dest


def timestamp(value, canonical):
    if canonical:
        stamp = datetime.fromisoformat(value)
        if stamp.utcoffset() is None or stamp.utcoffset().total_seconds() != 0:
            raise ValueError("canonical timestamps require an explicit zero UTC offset")
        return stamp.astimezone(UTC)
    # Dukascopy 'Gmt time' export with day.month.year, milliseconds, explicitly selected UTC.
    return datetime.strptime(value, "%d.%m.%Y %H:%M:%S.%f").replace(tzinfo=UTC)


def inspect(path, expected_day, instrument=None):
    """Report pilot quality only. Reject non-discovery dates before reporting prices."""
    if not DISCOVERY_START.date() <= expected_day < DISCOVERY_END.date():
        raise ValueError("pilot must be in the discovery partition")
    count = ties = locked = long_gaps = duplicates = 0
    previous = first = None
    total = max_spread = Decimal(0)
    max_gap = 0.0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        names = reader.fieldnames or []
        if len(set(names)) != len(names):
            raise ValueError("duplicate header")
        canonical = "timestamp_utc" in names
        keys = ("timestamp_utc", "bid", "ask") if canonical else ("Gmt time", "Bid", "Ask")
        if not set(keys).issubset(names):
            raise ValueError("unsupported header; preserve original and document the adapter")
        for row in reader:
            try:
                if None in row or any(row[k] is None for k in keys):
                    raise ValueError("malformed row")
                stamp = timestamp(row[keys[0]], canonical)
                if stamp.date() != expected_day:
                    raise ValueError("row outside declared UTC pilot day")
                quote = Quote(stamp, Decimal(row[keys[1]]), Decimal(row[keys[2]]), instrument)
                spread = quote.ask - quote.bid
                if previous:
                    gap = (quote.time - previous.time).total_seconds()
                    if gap < 0:
                        raise ValueError("out-of-order quote")
                    ties += gap == 0
                    duplicates += previous == quote
                    max_gap = max(gap, max_gap)
                    long_gaps += gap > 60
            except (ValueError, InvalidOperation, TypeError) as exc:
                raise ValueError(f"CSV line {reader.line_num}: {exc}") from exc
            if first is None:
                first = stamp
            previous = quote
            locked += spread == 0
            total += spread
            max_spread = max(spread, max_spread)
            count += 1
    if not count:
        raise ValueError("empty export")
    return {"rows": count, "first_utc": first.isoformat(), "last_utc": previous.time.isoformat(),
            "same_timestamp_pairs": ties, "identical_consecutive_quotes": duplicates,
            "locked_quotes": locked, "gaps_over_60s": long_gaps, "max_gap_seconds": max_gap,
            "mean_spread_price_units_quote_weighted": str(total / count),
            "max_spread_price_units": str(max_spread), "coverage_status": "requires calendar review"}
