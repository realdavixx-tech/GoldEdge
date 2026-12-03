"""BOOK-010 immutable EURUSD discovery input adapter.

No discovery replay is released by this module. The batch entry point
must check its separate execution release before reading any inputs.
"""
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from .execution import Quote, check
from .price_action_session import SessionClock

INVENTORY_SHA256 = "42769da0aa73777e428652563f809b6868a7fdd5df4d2c390347644d6a45dba2"
QA_SHA256 = "53fc3971cf9feecf0d6324a1f411f01afdf6b500a35fd676c5a795e98893a159"
INPUT_RELATIVE = Path("local/historical-acquisition/fx-london/parquet/EURUSD")
QA_RELATIVE = Path("local/research/BOOK-010/BOOK-010_EURUSD_GATE1_QA.json")
EXPECTED_TICKS = 29447816
MISSING_DATES = frozenset(date.fromisoformat(s) for s in (
    "2015-01-01", "2015-12-25", "2016-01-01", "2017-12-25",
    "2018-01-01", "2018-12-25", "2019-01-01", "2019-12-25",
    "2020-01-01", "2020-12-25", "2021-01-01"
))


def weekdays():
    day = date(2015, 1, 1)
    while day <= date(2021, 12, 31):
        if day.weekday() < 5:
            yield day
        day += timedelta(days=1)


def checked_path(root, relative):
    root = Path(root).resolve(strict=True)
    relative = Path(relative)
    check(not relative.is_absolute() and not relative.anchor
          and ".." not in relative.parts, "Nonrelative discovery path")
    path = root / relative
    check(path.resolve(strict=True) == path,
          "Redirected or noncanonical discovery path")
    check(path.is_file(), "Expected discovery file")
    return path


def day_path(day):
    SessionClock.london_discovery(day)
    return INPUT_RELATIVE / str(day.year) / day.isoformat() / "ticks.parquet"


@dataclass(frozen=True)
class DayInput:
    day: date
    digest: str
    ticks: int
    size: int
    first_ms: int
    last_ms: int


def stamp(value):
    dt = datetime.fromisoformat(value)
    check(dt.utcoffset() == timedelta(0) and dt.microsecond % 1000 == 0,
          "Invalid UTC metadata clock")
    epoch = datetime(1970, 1, 1, tzinfo=dt.tzinfo)
    delta = dt-epoch
    return (delta.days*86400+delta.seconds)*1000+delta.microseconds//1000


def read_entry(root, day):
    relative = day_path(day)
    path = checked_path(root, relative)
    sidecar = checked_path(root, relative.with_name("ticks.meta.json"))
    meta = json.loads(sidecar.read_text(encoding="utf-8-sig"))
    check(meta["symbol"] == "EURUSD" and meta["unit"] == day.isoformat(),
          "Unexpected source identity")
    check(type(meta["ticks"]) is int and meta["ticks"] > 0,
          "Invalid metadata count")
    check(type(meta["parquet_bytes"]) is int and meta["parquet_bytes"] > 0,
          "Invalid metadata size")
    check(bool(meta["raw_intervals"]), "Missing source provenance")
    payload = path.read_bytes()
    digest = sha256(payload).hexdigest()
    check(digest == meta["parquet_sha256"]
          and len(payload) == meta["parquet_bytes"], "Input hash/size mismatch")
    first, last = stamp(meta["first_utc"]), stamp(meta["last_utc"])
    clock = SessionClock.london_discovery(day)
    check(clock.start_ms <= first <= last < clock.end_ms,
          "Metadata outside session")
    return DayInput(day, digest, meta["ticks"], len(payload), first, last)


def inventory_hash(entries):
    digest = sha256()
    for entry in entries:
        digest.update(
            f"{entry.day}|{entry.digest}|{entry.ticks}\n".encode()
        )
    return digest.hexdigest()


def verify_inventory(root):
    """Use only the exact frozen discovery weekdays, never scan later years."""
    qa = checked_path(root, QA_RELATIVE)
    check(sha256(qa.read_bytes()).hexdigest() == QA_SHA256,
          "QA evidence fingerprint mismatch")
    entries = []
    for day in weekdays():
        if day in MISSING_DATES:
            # Do not silently include newly acquired data.
            check(not (Path(root)/day_path(day)).exists(),
                  "Previously missing day now present; manifest changed")
            continue
        entries.append(read_entry(root, day))
    check(len(entries) == 1816 and sum(e.ticks for e in entries) == EXPECTED_TICKS,
          "Unexpected discovery count")
    check(inventory_hash(entries) == INVENTORY_SHA256,
          "Frozen inventory fingerprint mismatch")
    return tuple(entries)


def decode_day(payload, entry):
    """Validate the exact hashed byte buffer before yielding any quotes."""
    import numpy as np
    import polars as pl

    check(len(payload) == entry.size and sha256(payload).hexdigest() == entry.digest,
          "Input changed after inventory verification")
    df = pl.read_parquet(BytesIO(payload))
    schema = {
        "timestamp_utc": pl.Datetime("ms", "UTC"),
        "bid": pl.Float64, "ask": pl.Float64,
        "bid_volume": pl.Float64, "ask_volume": pl.Float64,
    }
    check(list(df.schema.items()) == list(schema.items()), "Unexpected schema")
    check(df.height == entry.ticks and not any(df.null_count().row(0)),
          "Invalid row count/null")
    ts = df["timestamp_utc"].cast(pl.Int64).to_numpy()
    bid, ask = df["bid"].to_numpy(), df["ask"].to_numpy()
    bv, av = df["bid_volume"].to_numpy(), df["ask_volume"].to_numpy()
    check(all(np.isfinite(v).all() for v in (bid, ask, bv, av)),
          "Nonfinite tick field")
    check(bool(np.all((bid > 0) & (ask >= bid) & (bv >= 0) & (av >= 0))),
          "Invalid quote geometry")
    check(bool(np.all(np.diff(ts) > 0)), "Non-increasing source clock")
    clock = SessionClock.london_discovery(entry.day)
    check(int(ts[0]) == entry.first_ms and int(ts[-1]) == entry.last_ms
          and clock.start_ms <= ts[0] <= ts[-1] < clock.end_ms,
          "Source clock outside verified metadata")
    for price in (bid, ask):
        scaled = price*100000
        check(bool(np.all(np.abs(scaled-np.rint(scaled)) <= 0.00001)),
              "Off-grid source price")
    return tuple(Quote(int(t), float(b), float(a))
                 for t, b, a in zip(ts, bid, ask))


def load_day(root, entry):
    return decode_day(checked_path(root, day_path(entry.day)).read_bytes(), entry)
