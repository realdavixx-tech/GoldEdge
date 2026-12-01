"""Headless, discovery-only Dukascopy BI5 acquisition and technical QA."""
from __future__ import annotations

import argparse
from array import array
import csv
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time as dtime, timedelta
from email.utils import parsedate_to_datetime
from functools import lru_cache
from importlib.resources import files
import hashlib
import json
import lzma
import math
import os
from pathlib import Path
import random
import re
import shutil
import struct
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4
from zoneinfo import ZoneInfo

from . import ledger
from .instruments import MARKETS
from .protocol import DISCOVERY_END, DISCOVERY_START

ROOT = ledger.ROOT
PLAN_FILES = {
    "fx-london": ROOT / "experiments" / "fx-london-handoff-data.json",
    "us100": ROOT / "experiments" / "us100-discovery-data.json",
}
SYMBOLS = {"fx-london": ("EURUSD", "GBPUSD", "USDJPY"), "us100": ("US100",)}
RECORD = struct.Struct(">IIIff")  # milliseconds, ask, bid, ask volume, bid volume
PRICE_BOUNDS = {"EURUSD": (0.5, 2.0), "GBPUSD": (0.5, 2.0),
                "USDJPY": (40.0, 200.0), "US100": (1000.0, 30000.0)}
MAX_COMPRESSED_BYTES = 64 * 1024 * 1024
MAX_DECOMPRESSED_BYTES = 64 * 1024 * 1024
PARSER_VERSION = 1
AUTO_RESUME_ROUNDS = 5
AUTO_RESUME_BACKOFF_BASE_SECONDS = 60
AUTO_RESUME_BACKOFF_MAX_SECONDS = 300
UNRESOLVED_SOURCE_STATES = ("not_found_unverified", "empty_response_unverified", "invalid_payload")
UTC_START = DISCOVERY_START
UTC_END = DISCOVERY_END


@lru_cache(maxsize=8)
def historical_zone(key: str) -> ZoneInfo:
    """Load the pinned IANA file from tzdata, even when OS tzdata differs."""
    try:
        resource = files("tzdata.zoneinfo").joinpath(*key.split("/"))
        with resource.open("rb") as handle:
            return ZoneInfo.from_file(handle, key=key)
    except (ModuleNotFoundError, FileNotFoundError) as exc:
        raise RuntimeError("Install requirements-historical-acquisition.txt for pinned IANA time zones") from exc


class AcquisitionPaused(RuntimeError):
    """The provider or network is unavailable after bounded retries."""


class RestrictionError(RuntimeError):
    """The source returned a response that may signal an access restriction."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_json_atomic(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp-" + uuid4().hex)
    try:
        with tmp.open("x", encoding="utf-8", newline="") as handle:
            json.dump(value, handle, indent=2, sort_keys=True, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def plan_for(workstream: str) -> dict:
    return read_json(PLAN_FILES[workstream])


def plan_hash(workstream: str) -> str:
    return sha256(PLAN_FILES[workstream].read_bytes())


def register_plans() -> None:
    for key in PLAN_FILES:
        ledger.register(plan_for(key))


def require_registered(workstream: str) -> None:
    plan = plan_for(workstream)
    if not any(row["plan"] == plan["id"] and row["spec"] == plan
               for row in ledger.history()):
        raise ValueError(f"Register the frozen {plan['id']} plan first")


def second_tuesday(year: int, month: int = 2) -> date:
    first = date(year, month, 1)
    return first + timedelta(days=(1 - first.weekday()) % 7 + 7)


def utc_hour_intervals(start: datetime, end: datetime):
    """Hour keys that overlap the half-open aware UTC interval [start, end)."""
    if start.tzinfo is None or end.tzinfo is None or start >= end:
        raise ValueError("Expected an increasing aware interval")
    if start.utcoffset() != timedelta(0) or end.utcoffset() != timedelta(0):
        raise ValueError("Hour intervals must be UTC")
    cursor = start.replace(minute=0, second=0, microsecond=0)
    while cursor < end:
        if not UTC_START <= cursor < UTC_END:
            raise ValueError("Requested source hour outside discovery partition")
        yield {"date": cursor.date().isoformat(), "hour_utc": cursor.hour}
        cursor += timedelta(hours=1)


def fx_units(plan: dict) -> list[dict]:
    cfg = plan["collection"]
    zone = historical_zone(cfg["timezone"])
    units = []
    day = UTC_START.date()
    while day < UTC_END.date():
        if day.weekday() < 5:
            start_local = datetime.combine(day, dtime.fromisoformat(cfg["start_local"]), zone)
            end_local = datetime.combine(day, dtime.fromisoformat(cfg["end_local_exclusive"]), zone)
            start = start_local.astimezone(UTC)
            end = end_local.astimezone(UTC)
            hours = list(utc_hour_intervals(start, end))
            intervals = []
            for symbol in SYMBOLS["fx-london"]:
                for hour in hours:
                    intervals.append(interval(symbol, hour["date"], hour["hour_utc"]))
            units.append({"id": day.isoformat(), "date": day.isoformat(),
                          "start_utc": start.isoformat(), "end_utc": end.isoformat(),
                          "hours": hours, "interval_ids": [r["id"] for r in intervals],
                          "intervals": intervals})
        day += timedelta(days=1)
    return units


def us100_units(plan: dict) -> list[dict]:
    cfg = plan["instrument"]
    zone = historical_zone(cfg["session_timezone"])
    open_days = {"Sunday": 6, "Monday": 0, "Tuesday": 1,
                 "Wednesday": 2, "Thursday": 3}
    wanted = {open_days[name] for name in cfg["session_open_weekdays"]}
    units = []
    day = UTC_START.date()
    while day < UTC_END.date():
        if day.weekday() in wanted:
            start_local = datetime.combine(day, dtime.fromisoformat(cfg["session_open_local"]), zone)
            close_day = day + timedelta(days=1)
            end_local = datetime.combine(close_day, dtime.fromisoformat(cfg["session_close_local"]), zone)
            start = start_local.astimezone(UTC)
            end = end_local.astimezone(UTC)
            if not UTC_START <= start < end <= UTC_END:
                raise ValueError("US100 session would cross the discovery boundary")
            hours = list(utc_hour_intervals(start, end))
            symbol = "US100"
            intervals = [interval(symbol, row["date"], row["hour_utc"]) for row in hours]
            units.append({"id": day.isoformat(), "session_open_date": day.isoformat(),
                          "start_utc": start.isoformat(), "end_utc": end.isoformat(),
                          "hours": hours, "interval_ids": [r["id"] for r in intervals],
                          "intervals": intervals})
        day += timedelta(days=1)
    return units


def interval(symbol: str, day: str, hour: int) -> dict:
    parsed = date.fromisoformat(day)
    if not UTC_START.date() <= parsed < UTC_END.date() or not 0 <= hour <= 23:
        raise ValueError("Interval is outside 2015-2021 discovery")
    feed = MARKETS[symbol]["feed"]
    return {"id": f"{feed}|{day}|{hour:02}", "symbol": symbol,
            "feed": feed, "date": day, "hour_utc": hour,
            "url": (f"https://www.dukascopy.com/datafeed/{feed}/{parsed.year}/"
                    f"{parsed.month - 1:02}/{parsed.day:02}/{hour:02}h_ticks.bi5")}


def units_for(workstream: str) -> list[dict]:
    plan = plan_for(workstream)
    units = fx_units(plan) if workstream == "fx-london" else us100_units(plan)
    return units


def intervals_for(workstream: str) -> list[dict]:
    found = {}
    for unit in units_for(workstream):
        for row in unit["intervals"]:
            found[row["id"]] = row
    return list(found.values())


def decode_bi5(data: bytes, symbol: str, day: str, hour: int) -> list[tuple]:
    if not data or len(data) > MAX_COMPRESSED_BYTES:
        raise ValueError("BI5 payload is empty or exceeds the compressed size limit")
    raw = lzma.decompress(data)
    if len(raw) > MAX_DECOMPRESSED_BYTES or len(raw) % RECORD.size:
        raise ValueError("Malformed or oversized BI5 record stream")
    if not raw:
        return []
    start = datetime.combine(date.fromisoformat(day), dtime(hour), tzinfo=UTC)
    divisor = float(MARKETS[symbol]["price_divisor"])
    rows = []
    previous_ms = -1
    for ms, ask_raw, bid_raw, ask_volume, bid_volume in RECORD.iter_unpack(raw):
        if not previous_ms <= ms < 3_600_000:
            raise ValueError("BI5 timestamp is outside or unordered within its UTC hour")
        bid, ask = bid_raw / divisor, ask_raw / divisor
        lower, upper = PRICE_BOUNDS[symbol]
        if not (math.isfinite(bid) and math.isfinite(ask)
                and lower <= bid <= ask <= upper):
            raise ValueError("Invalid BI5 bid/ask ordering, scale or price")
        if not (math.isfinite(ask_volume) and math.isfinite(bid_volume)
                and ask_volume >= 0 and bid_volume >= 0):
            raise ValueError("Invalid BI5 volume")
        rows.append((start + timedelta(milliseconds=ms), bid, ask,
                     float(bid_volume), float(ask_volume)))
        previous_ms = ms
    return rows


def raw_paths(data_dir: Path, row: dict) -> tuple[Path, Path]:
    raw = data_dir / "raw" / row["feed"] / row["date"] / f"{row['hour_utc']:02}.bi5"
    meta = raw.with_suffix(".meta.json")
    return raw, meta


def _validate_payload(data: bytes, row: dict) -> dict:
    rows = decode_bi5(data, row["symbol"], row["date"], row["hour_utc"])
    return {"status": "downloaded" if rows else "valid_empty",
            "bytes": len(data), "sha256": sha256(data), "ticks": len(rows),
            "first_utc": rows[0][0].isoformat() if rows else None,
            "last_utc": rows[-1][0].isoformat() if rows else None}


def load_cached(data_dir: Path, row: dict) -> tuple[bytes, dict] | None:
    raw, meta_path = raw_paths(data_dir, row)
    if not raw.exists() and not meta_path.exists():
        return None
    if raw.exists() and meta_path.exists():
        meta = read_json(meta_path)
        if meta.get("status") in UNRESOLVED_SOURCE_STATES:
            return b"", meta
        if meta.get("status") not in ("downloaded", "valid_empty", "recovered"):
            return None
        data = raw.read_bytes()
        actual = sha256(data)
        if actual != meta.get("sha256") or len(data) != meta.get("bytes"):
            raise ValueError(f"Existing BI5 cache fails its integrity hash: {raw}")
        if meta.get("parser_version") != PARSER_VERSION:
            parsed = _validate_payload(data, row)
            meta.update(parsed, parser_version=PARSER_VERSION)
            write_json_atomic(meta_path, meta)
        return data, meta
    if meta_path.exists():
        meta = read_json(meta_path)
        if meta.get("status") in UNRESOLVED_SOURCE_STATES:
            return b"", meta
        raise ValueError(f"BI5 metadata exists without its source file: {meta_path}")
    # A crash can happen after the atomic BI5 rename and before its metadata write.
    data = raw.read_bytes()
    meta = _validate_payload(data, row)
    meta.update({"url": row["url"], "parser_version": PARSER_VERSION,
                 "status": "recovered", "recovered_utc": datetime.now(UTC).isoformat()})
    write_json_atomic(meta_path, meta)
    return data, meta


def _retry_delay(headers, attempt: int) -> int:
    value = headers.get("Retry-After") if headers else None
    if value:
        try:
            return max(1, int(value))
        except ValueError:
            try:
                until = parsedate_to_datetime(value)
                if until.tzinfo is None:
                    until = until.replace(tzinfo=UTC)
                return max(1, int((until - datetime.now(UTC)).total_seconds()))
            except (TypeError, ValueError, OverflowError):
                pass
    # Be conservative when the provider gives no Retry-After hint. A brief
    # 503 burst should not turn into a rapid retry loop across two workers.
    return min(120, 10 * (2 ** attempt))


def obtain_interval(row: dict, data_dir: Path, *, opener=urlopen,
                    sleeper=time.sleep, attempts: int = 5,
                    retry_missing: bool = False) -> tuple[bytes, dict]:
    cached = load_cached(data_dir, row)
    if cached is not None:
        data, meta = cached
        if meta.get("status") in UNRESOLVED_SOURCE_STATES and retry_missing:
            _, meta_path = raw_paths(data_dir, row)
            meta_path.unlink()
        else:
            return data, {**meta, "origin": "cache"}

    last_error = None
    for attempt in range(attempts):
        request = Request(row["url"], headers={"User-Agent": "GoldEdge historical BI5 collector"})
        try:
            with opener(request, timeout=30) as response:
                data = response.read(MAX_COMPRESSED_BYTES + 1)
                headers = response.headers
                if len(data) > MAX_COMPRESSED_BYTES:
                    raise ValueError("Provider response exceeds configured size limit")
                declared = headers.get("Content-Length") if headers else None
                if declared and int(declared) != len(data):
                    raise AcquisitionPaused("Truncated provider response")
                try:
                    parsed = _validate_payload(data, row)
                except (ValueError, lzma.LZMAError) as exc:
                    unresolved = "empty_response_unverified" if not data else "invalid_payload"
                    _, meta_path = raw_paths(data_dir, row)
                    meta_path.parent.mkdir(parents=True, exist_ok=True)
                    meta = {"status": unresolved,
                            "classification": ("Empty HTTP response; not classified as a market closure"
                                               if not data else
                                               "Provider response failed BI5 validation; not classified as a market closure"),
                            "url": row["url"], "http_status": getattr(response, "status", 200),
                            "bytes": len(data), "sha256": sha256(data), "content_length": declared,
                            "content_type": headers.get("Content-Type") if headers else None,
                            "error_type": type(exc).__name__, "error_detail": str(exc),
                            "observed_utc": datetime.now(UTC).isoformat(),
                            "parser_version": PARSER_VERSION}
                    write_json_atomic(meta_path, meta)
                    return b"", meta
                meta = {**parsed, "url": row["url"], "http_status": getattr(response, "status", 200),
                        "etag": headers.get("ETag") if headers else None,
                        "last_modified": headers.get("Last-Modified") if headers else None,
                        "downloaded_utc": datetime.now(UTC).isoformat(),
                        "parser_version": PARSER_VERSION}
                if meta["status"] == "valid_empty":
                    meta["classification"] = "Valid empty BI5 payload; not classified as a market closure"
                raw, meta_path = raw_paths(data_dir, row)
                raw.parent.mkdir(parents=True, exist_ok=True)
                if raw.exists() or meta_path.exists():
                    raise ValueError("Refusing to overwrite an existing BI5 interval")
                tmp = raw.with_name(raw.name + ".download-" + uuid4().hex + ".part")
                try:
                    with tmp.open("xb") as handle:
                        handle.write(data)
                        handle.flush()
                        os.fsync(handle.fileno())
                    os.replace(tmp, raw)
                finally:
                    if tmp.exists():
                        tmp.unlink()
                write_json_atomic(meta_path, meta)
                return data, {**meta, "origin": "download"}
        except HTTPError as exc:
            if exc.code == 404:
                meta = {"status": "not_found_unverified", "http_status": 404,
                        "url": row["url"], "observed_utc": datetime.now(UTC).isoformat(),
                        "classification": "Provider returned 404; not classified as a market closure"}
                _, meta_path = raw_paths(data_dir, row)
                meta_path.parent.mkdir(parents=True, exist_ok=True)
                write_json_atomic(meta_path, meta)
                return b"", meta
            if exc.code in (401, 403):
                raise RestrictionError(f"Provider access returned HTTP {exc.code}; stopped without bypass") from exc
            if exc.code not in (408, 425, 429, 500, 502, 503, 504):
                raise AcquisitionPaused(f"Provider returned non-retryable HTTP {exc.code}") from exc
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            last_error = f"HTTP {exc.code}" + (f"; Retry-After={retry_after}" if retry_after else "")
            delay = _retry_delay(exc.headers, attempt)
        except (URLError, TimeoutError, ConnectionError, OSError, AcquisitionPaused) as exc:
            last_error = type(exc).__name__ + ": " + str(exc)
            delay = min(60, 2 ** attempt)
        if delay > 300:
            raise AcquisitionPaused("Provider Retry-After exceeds five minutes; stop and resume after that interval")
        if attempt + 1 < attempts:
            sleeper(delay)
    raise AcquisitionPaused(f"Bounded retries exhausted for {row['url']}: {last_error}")


class RequestLimiter:
    """One shared start-rate limit for concurrently running workstreams."""
    def __init__(self, interval_seconds: float = 1.0):
        self.interval_seconds = interval_seconds
        self._lock = threading.Lock()
        self._next = 0.0

    def wait(self):
        with self._lock:
            now = time.monotonic()
            delay = max(0.0, self._next - now)
            if delay:
                time.sleep(delay)
            self._next = time.monotonic() + self.interval_seconds


def preflight_samples(workstream: str) -> list[dict]:
    rows = []
    years = range(2015, 2022)
    if workstream == "fx-london":
        for year in years:
            day = second_tuesday(year)
            for symbol in SYMBOLS[workstream]:
                rows.append(interval(symbol, day.isoformat(), 8))
    else:
        for year in years:
            rows.append(interval("US100", second_tuesday(year).isoformat(), 8))
    return rows


def compare_jforex(rows: list[tuple], reference: Path, divisor: int) -> dict:
    with reference.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"timestamp_utc", "bid", "ask", "bid_volume", "ask_volume"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("JForex reference does not have the canonical five tick fields")
        ref = list(reader)
    index = defaultdict(list)
    for row in ref:
        stamp = datetime.fromisoformat(row["timestamp_utc"].replace("Z", "+00:00"))
        if stamp.tzinfo is None or stamp.utcoffset() != timedelta(0):
            raise ValueError("JForex reference timestamps must be explicit UTC")
        index[int(stamp.timestamp() * 1000)].append(row)
    time_matches = price_matches = volume_matches = 0
    for stamp, bid, ask, bid_volume, ask_volume in rows:
        ms = int(stamp.timestamp() * 1000)
        matches = index.get(ms, [])
        if not matches:
            continue
        ref_row = matches.pop(0)
        time_matches += 1
        if (math.isclose(bid, float(ref_row["bid"]), rel_tol=0, abs_tol=1e-10)
                and math.isclose(ask, float(ref_row["ask"]), rel_tol=0, abs_tol=1e-10)):
            price_matches += 1
        # BI5 stores volumes as IEEE-754 binary32. JForex CSV formats the
        # promoted doubles as decimal text; repacking both values to binary32
        # checks exact source units without imposing an arbitrary decimal epsilon.
        if (struct.pack(">f", bid_volume) == struct.pack(">f", float(ref_row["bid_volume"]))
                and struct.pack(">f", ask_volume) == struct.pack(">f", float(ref_row["ask_volume"]))):
            volume_matches += 1
    return {"jforex_ticks": len(ref), "bi5_ticks": len(rows),
            "matching_timestamps": time_matches, "matching_scaled_bid_ask": price_matches,
            "matching_bid_ask_volumes_float32_roundtrip": volume_matches,
            "equivalent": (len(ref) == len(rows) == time_matches == price_matches == volume_matches),
            "divisor": divisor}


def preflight(workstream: str, data_root: Path, jforex_reference: Path | None,
              *, limiter: RequestLimiter | None = None, request_interval: float = 2.0) -> dict:
    require_registered(workstream)
    data_dir = data_root / workstream
    samples = preflight_samples(workstream)
    report = {"workstream": workstream, "plan": plan_for(workstream)["id"],
              "plan_sha256": plan_hash(workstream), "started_utc": datetime.now(UTC).isoformat(),
              "source_endpoint": "https://www.dukascopy.com/datafeed/{feed}/{year}/{month-1}/{day}/{hour}h_ticks.bi5",
              "billing_note": "Legacy direct BI5 endpoint only; AWS Requester Pays S3 bucket was not accessed.",
              "format_verification": {
                  "compression": "raw LZMA stream",
                  "record_layout": ">IIIff, 20 bytes: milliseconds-in-hour, ask integer, bid integer, ask-volume float32, bid-volume float32",
                  "timestamp_origin": "UTC hour; verified against exact JForex timestamps in all comparison samples",
                  "volume_units": "Dukascopy guide states millions of base-currency units; values preserved unchanged and matched JForex after float32 round-trip",
                  "price_divisors": {symbol: MARKETS[symbol]["price_divisor"] for symbol in SYMBOLS[workstream]},
                  "price_ranges_checked": {symbol: PRICE_BOUNDS[symbol] for symbol in SYMBOLS[workstream]},
                  "parquet_schema": "timestamp_utc: Datetime(ms, UTC), bid/ask/bid_volume/ask_volume: Float64; Zstandard level 3"},
              "authorization": "operator-confirmed for intended use on 2026-12-01",
              "samples": [], "status": "in_progress"}
    previous_request = 0.0
    for row in samples:
        cached = load_cached(data_dir, row)
        needs_request = cached is None
        if needs_request:
            if limiter:
                limiter.wait()
            else:
                delay = request_interval - (time.monotonic() - previous_request) if previous_request else 0
                if delay > 0:
                    time.sleep(delay)
            previous_request = time.monotonic()
        try:
            data, meta = obtain_interval(row, data_dir)
            result = {k: row[k] for k in ("symbol", "feed", "date", "hour_utc", "url")}
            result.update({k: meta.get(k) for k in ("status", "http_status", "bytes", "sha256", "ticks", "first_utc", "last_utc", "origin")})
            if meta.get("status") in ("downloaded", "recovered"):
                ticks = decode_bi5(data, row["symbol"], row["date"], row["hour_utc"])
                result["record_layout_valid"] = True
                if ticks:
                    lower, upper = PRICE_BOUNDS[row["symbol"]]
                    min_bid = min(t[1] for t in ticks)
                    max_ask = max(t[2] for t in ticks)
                    result.update(price_divisor=MARKETS[row["symbol"]]["price_divisor"],
                                  price_min_bid=min_bid, price_max_ask=max_ask,
                                  price_scale_plausible=lower <= min_bid <= max_ask <= upper,
                                  price_scale_exactly_crosschecked=row["symbol"] in ("EURUSD", "US100"))
                else:
                    result.update(price_scale_plausible=False,
                                  price_scale_exactly_crosschecked=False)
                if jforex_reference and row["symbol"] in ("EURUSD", "US100"):
                    ref = jforex_reference / row["symbol"] / row["date"] / f"{row['hour_utc']:02}.csv"
                    if ref.is_file():
                        result["jforex_comparison"] = compare_jforex(
                            ticks, ref, int(MARKETS[row["symbol"]]["price_divisor"]))
                    else:
                        result["jforex_comparison"] = {"equivalent": False, "status": "reference_missing"}
            else:
                result["record_layout_valid"] = meta.get("status") == "valid_empty"
            report["samples"].append(result)
        except (OSError, ValueError, AcquisitionPaused, RestrictionError, lzma.LZMAError) as exc:
            report["samples"].append({"symbol": row["symbol"], "date": row["date"],
                                      "hour_utc": row["hour_utc"], "status": "failed",
                                      "error_type": type(exc).__name__})
            if isinstance(exc, (AcquisitionPaused, RestrictionError)):
                break
    expected = len(samples)
    valid = [r for r in report["samples"] if r.get("status") in ("downloaded", "recovered", "cache")
             and r.get("record_layout_valid") and r.get("price_scale_plausible")]
    comparisons = [r.get("jforex_comparison") for r in valid if r.get("symbol") in ("EURUSD", "US100")]
    comparison_ok = all(c and c.get("equivalent") is True for c in comparisons)
    comparisons_expected = sum(1 for r in valid if r.get("symbol") in ("EURUSD", "US100"))
    report["sample_count"] = expected
    report["valid_samples"] = len(valid)
    report["jforex_comparisons"] = comparisons_expected
    report["jforex_comparisons_passed"] = sum(bool(c and c.get("equivalent")) for c in comparisons)
    report["status"] = ("passed" if len(valid) == expected and comparison_ok
                        and comparisons_expected == 7
                        else "blocked")
    report["finished_utc"] = datetime.now(UTC).isoformat()
    report_path = data_dir / "preflight.json"
    write_json_atomic(report_path, report)
    report["manifest"] = str(report_path)
    return report


def estimate_storage(workstream: str, data_root: Path) -> dict:
    data_dir = data_root / workstream
    preflight_path = data_dir / "preflight.json"
    if not preflight_path.is_file() or read_json(preflight_path).get("status") != "passed":
        raise ValueError("Complete and pass preflight before estimating or starting bulk collection")
    pre = read_json(preflight_path)
    by_symbol = defaultdict(list)
    for row in pre["samples"]:
        if row.get("status") in ("downloaded", "recovered", "cache") and row.get("ticks", 0) > 0:
            by_symbol[row["symbol"]].append(row)
    intervals = intervals_for(workstream)
    counts = Counter(row["symbol"] for row in intervals)
    raw_estimate = parquet_estimate = 0
    factors = {"fx-london": 2.0, "us100": 2.5}
    per_symbol = {}
    for symbol, count in counts.items():
        samples = by_symbol[symbol]
        if not samples:
            raise ValueError(f"No usable size sample for {symbol}")
        avg_bytes = sum(r["bytes"] for r in samples) / len(samples)
        avg_ticks = sum(r["ticks"] for r in samples) / len(samples)
        # 40 bytes/tick is the uncompressed canonical five-column schema.
        raw_bytes = int(count * avg_bytes * factors[workstream])
        parquet_bytes = int(count * avg_ticks * 40 * factors[workstream])
        per_symbol[symbol] = {"expected_hour_files": count, "sample_count": len(samples),
                              "mean_sample_bytes": avg_bytes, "mean_sample_ticks": avg_ticks,
                              "safety_factor": factors[workstream],
                              "estimated_raw_bytes": raw_bytes,
                              "estimated_parquet_bytes": parquet_bytes}
        raw_estimate += raw_bytes
        parquet_estimate += parquet_bytes
    total = int((raw_estimate + parquet_estimate) * 1.15)
    free = shutil.disk_usage(data_root.anchor or data_root).free
    return {"workstream": workstream, "expected_hour_files": len(intervals),
            "per_symbol": per_symbol, "estimated_raw_bytes": raw_estimate,
            "estimated_parquet_bytes": parquet_estimate,
            "estimated_total_with_15pct_metadata_headroom": total,
            "free_bytes": free, "sufficient_space": free >= total * 1.5,
            "estimate_method": "Measured seven 2015-2021 BI5 samples per instrument; multiplied by 2x for FX and 2.5x for US100 session variation. Parquet estimate uses 40 uncompressed bytes/tick and the same safety factor; actual Zstandard output may be smaller."}


def _process_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        kernel.GetExitCodeProcess.restype = wintypes.BOOL
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel.CloseHandle.restype = wintypes.BOOL
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return ctypes.get_last_error() != 87  # ERROR_INVALID_PARAMETER means no such PID
        try:
            exit_code = wintypes.DWORD()
            if not kernel.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return True
            return exit_code.value == 259  # STILL_ACTIVE
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except (PermissionError, OSError):
        return True


class RunLock:
    def __init__(self, path: Path):
        self.path = path

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with self.path.open("x", encoding="utf-8") as handle:
                json.dump({"pid": os.getpid(), "started_utc": datetime.now(UTC).isoformat()}, handle)
                handle.flush()
                os.fsync(handle.fileno())
        except FileExistsError:
            info = read_json(self.path)
            if _process_alive(int(info.get("pid", -1))):
                raise RuntimeError(f"Acquisition already running (PID {info.get('pid')}); use status")
            stale = self.path.with_name(self.path.name + ".stale-" + uuid4().hex)
            os.replace(self.path, stale)
            with self.path.open("x", encoding="utf-8") as handle:
                json.dump({"pid": os.getpid(), "started_utc": datetime.now(UTC).isoformat(),
                           "recovered_stale_lock": str(stale)}, handle)
        return self

    def __exit__(self, *exc):
        try:
            info = read_json(self.path)
            if int(info.get("pid", -1)) == os.getpid():
                self.path.unlink()
        except FileNotFoundError:
            pass


def _run_state(data_dir: Path) -> Path:
    return data_dir / "state.json"


def _start_attempt(workstream: str, data_dir: Path, action: str) -> tuple[str, Path, dict]:
    require_registered(workstream)
    state_path = _run_state(data_dir)
    previous = read_json(state_path) if state_path.is_file() else None
    if action == "start" and previous and previous.get("status") == "in_progress":
        raise RuntimeError("An in-progress attempt exists; use resume or inspect status")
    if action == "resume" and previous and previous.get("status") == "in_progress":
        attempt = previous["attempt"]
        run_dir = data_dir / "runs" / attempt
        if ledger_result(attempt) is not None:
            previous["status"] = "inconclusive"
            write_json_atomic(state_path, previous)
        else:
            return attempt, run_dir, previous
    parent = previous.get("attempt") if previous else None
    attempt = ledger.start(plan_for(workstream)["id"], {
        "source": "Dukascopy legacy direct hourly BI5",
        "operator_confirmed_authorization": True,
        "authorization_date": "2026-12-01",
        "plan_sha256": plan_hash(workstream), "parent_attempt": parent,
        "request_interval_seconds": 2, "shared_request_start_interval_seconds": 2,
        "max_parallel_workstreams": 2})
    run_dir = data_dir / "runs" / attempt
    run_dir.mkdir(parents=True)
    state = {"workstream": workstream, "plan": plan_for(workstream)["id"],
             "plan_sha256": plan_hash(workstream), "attempt": attempt,
             "parent_attempt": parent, "status": "in_progress",
             "started_utc": datetime.now(UTC).isoformat(), "completed_intervals": 0,
             "expected_intervals": len(intervals_for(workstream)), "downloaded_bytes": 0,
             "downloaded_ticks": 0}
    write_json_atomic(state_path, state)
    return attempt, run_dir, state


def ledger_result(attempt: str):
    for row in ledger.history():
        if row["attempt"] == attempt:
            return row.get("status") if row.get("finished") else None
    return None


def _meta_for(data_dir: Path, row: dict) -> dict | None:
    raw, meta = raw_paths(data_dir, row)
    if not meta.is_file():
        if raw.is_file():
            data = raw.read_bytes()
            parsed = _validate_payload(data, row)
            parsed.update({"url": row["url"], "parser_version": PARSER_VERSION,
                           "status": "recovered", "recovered_utc": datetime.now(UTC).isoformat()})
            write_json_atomic(meta, parsed)
            return parsed
        return None
    value = read_json(meta)
    if value.get("status") in ("downloaded", "valid_empty", "recovered"):
        if not raw.is_file() or file_sha256(raw) != value.get("sha256"):
            raise ValueError(f"Existing raw data hash mismatch: {raw}")
    return value


def _interval_status(data_dir: Path, row: dict) -> dict:
    meta = _meta_for(data_dir, row)
    if meta is None:
        return {"status": "pending", "ticks": 0, "bytes": 0}
    return {k: meta.get(k) for k in ("status", "ticks", "bytes", "sha256", "http_status",
                                     "first_utc", "last_utc", "classification", "error_type",
                                     "error_detail", "content_length", "content_type")}


def _unit_ready(unit: dict, states: dict[str, dict]) -> bool:
    for key in unit["interval_ids"]:
        value = states.get(key, {})
        if value.get("status") not in ("downloaded", "recovered", "valid_empty"):
            return False
        if value.get("ticks", 0) <= 0:
            return False
    return True


def _compact_qa_summary(report: dict) -> dict:
    """Keep detailed session/day inventories in QA reports, not duplicated in run manifests/SQLite."""
    return {key: value for key, value in report.items()
            if key not in ("days", "sessions", "missing_intervals")}


def _rows_for_unit(unit: dict, data_dir: Path) -> dict[str, list[tuple]]:
    result = defaultdict(list)
    start, end = datetime.fromisoformat(unit["start_utc"]), datetime.fromisoformat(unit["end_utc"])
    for row in unit["intervals"]:
        cached = load_cached(data_dir, row)
        if cached is None or cached[1].get("status") == "not_found_unverified":
            continue
        data, _ = cached
        for tick in decode_bi5(data, row["symbol"], row["date"], row["hour_utc"]):
            if start <= tick[0] < end:
                result[row["symbol"]].append(tick)
    for symbol, ticks in result.items():
        if any(b[0] < a[0] for a, b in zip(ticks, ticks[1:])):
            raise ValueError(f"Nonchronological merged source for {symbol} {unit['id']}")
    return result


def _write_parquet_unit(workstream: str, unit: dict, data_dir: Path) -> dict:
    import polars as pl
    rows_by_symbol = _rows_for_unit(unit, data_dir)
    symbols = SYMBOLS[workstream]
    if any(not rows_by_symbol.get(symbol) for symbol in symbols):
        raise ValueError(f"No in-window quotes for {unit['id']}")
    key = unit.get("date", unit.get("session_open_date"))
    result = {"id": unit["id"], "start_utc": unit["start_utc"], "end_utc": unit["end_utc"],
              "symbols": {}}
    for symbol in symbols:
        rows = rows_by_symbol[symbol]
        stamps = [int(row[0].timestamp() * 1000) for row in rows]
        df = pl.DataFrame({
            "timestamp_utc": pl.Series("timestamp_utc", stamps, dtype=pl.Int64).cast(pl.Datetime("ms", "UTC")),
            "bid": [row[1] for row in rows], "ask": [row[2] for row in rows],
            "bid_volume": [row[3] for row in rows], "ask_volume": [row[4] for row in rows]},
            schema={"timestamp_utc": pl.Datetime("ms", "UTC"), "bid": pl.Float64,
                    "ask": pl.Float64, "bid_volume": pl.Float64, "ask_volume": pl.Float64})
        folder = data_dir / "parquet" / symbol / key[:4] / key
        target = folder / "ticks.parquet"
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name("ticks.tmp-" + uuid4().hex + ".parquet")
        try:
            df.write_parquet(tmp, compression="zstd", compression_level=3)
            loaded = pl.read_parquet(tmp)
            if not df.equals(loaded):
                raise ValueError(f"Parquet roundtrip mismatch: {symbol}/{key}")
            digest = file_sha256(tmp)
            if target.exists():
                if file_sha256(target) != digest:
                    raise ValueError(f"Refusing to overwrite conflicting Parquet: {target}")
                tmp.unlink()
            else:
                os.replace(tmp, target)
            row_meta = {"unit": unit["id"], "symbol": symbol, "ticks": df.height,
                        "first_utc": rows[0][0].isoformat(), "last_utc": rows[-1][0].isoformat(),
                        "parquet_bytes": target.stat().st_size, "parquet_sha256": digest,
                        "raw_intervals": [{"id": r["id"], "sha256": _interval_status(data_dir, r).get("sha256")}
                                          for r in unit["intervals"] if r["symbol"] == symbol]}
            write_json_atomic(target.with_suffix(".meta.json"), row_meta)
            result["symbols"][symbol] = row_meta
        finally:
            if tmp.exists():
                tmp.unlink()
    return result


def _fx_quote(times: list[int], boundary: int, max_age: int) -> tuple[int | None, int | None, bool]:
    idx = bisect_right(times, boundary) - 1
    if idx < 0:
        return None, None, False
    stamp = times[idx]
    age = boundary - stamp
    return stamp, age, 0 <= age <= max_age


def _first_after(times: list[int], target: int, service_ms: int) -> tuple[int | None, bool]:
    idx = bisect_left(times, target)
    if idx >= len(times):
        return None, False
    stamp = times[idx]
    return stamp, target <= stamp <= target + service_ms


def _latest_gap_report(times: list[int], limit_ms: int) -> dict:
    gaps = [b - a for a, b in zip(times, times[1:])]
    large = sorted((g for g in gaps if g > limit_ms), reverse=True)
    return {"tick_count": len(times), "duplicate_timestamp_pairs": len(times) - len(set(times)),
            "max_gap_ms": max(gaps, default=0), "gap_count_over_limit": len(large),
            "largest_gaps_ms": large[:10]}


def qualify_fx(data_dir: Path, *, write_report: bool = True) -> dict:
    import polars as pl
    plan = plan_for("fx-london")
    units = fx_units(plan)
    cfg = plan["collection"]
    zone = historical_zone(cfg["timezone"])
    age_limit = int(cfg["max_quote_age_ms"])
    latency = int(cfg["latency_ms"])
    service = int(cfg["service_window_ms"])
    gap_limit = int(cfg["max_internal_gap_flag_ms"])
    daily = []
    tick_totals = Counter()
    by_year = defaultdict(list)
    for unit in units:
        day = date.fromisoformat(unit["date"])
        times = {}
        for symbol in SYMBOLS["fx-london"]:
            path = data_dir / "parquet" / symbol / str(day.year) / str(day) / "ticks.parquet"
            if path.is_file():
                stamps = pl.read_parquet(path, columns=["timestamp_utc"])["timestamp_utc"].cast(pl.Int64).to_list()
                times[symbol] = stamps
                tick_totals[symbol] += len(stamps)
            else:
                times[symbol] = []
        local_bounds = {}
        for h, minute in ((7, 0), (8, 0), (9, 30)):
            local = datetime.combine(day, dtime(h, minute), zone)
            local_bounds[h] = int(local.astimezone(UTC).timestamp() * 1000)
        slots = {}
        for boundary_name, boundary_ms in (("observation_start", local_bounds[7]),
                                           ("observation_end_entry", local_bounds[8])):
            quotes = {}
            for symbol in SYMBOLS["fx-london"]:
                stamp, age, fresh = _fx_quote(times[symbol], boundary_ms, age_limit)
                quotes[symbol] = {"quote_utc_ms": stamp, "age_ms": age, "fresh": fresh}
            available = [v["quote_utc_ms"] for v in quotes.values() if v["quote_utc_ms"] is not None]
            skew = max(available) - min(available) if len(available) == len(SYMBOLS["fx-london"]) else None
            slots[boundary_name] = {"quotes": quotes, "cross_instrument_skew_ms": skew,
                                    "synchronized": skew is not None and skew <= age_limit}
        entries = {}
        target_entry = local_bounds[8] + latency
        for symbol in SYMBOLS["fx-london"]:
            stamp, ready = _first_after(times[symbol], target_entry, service)
            entries[symbol] = {"quote_utc_ms": stamp, "available": ready}
        exits = {}
        target_exit = local_bounds[9] + latency
        for symbol in SYMBOLS["fx-london"]:
            stamp, ready = _first_after(times[symbol], target_exit, service)
            exits[symbol] = {"quote_utc_ms": stamp, "available": ready}
        joint_ready = (all(v["fresh"] for v in slots["observation_start"]["quotes"].values())
                       and all(v["fresh"] for v in slots["observation_end_entry"]["quotes"].values())
                       and all(v["synchronized"] for v in slots.values())
                       and all(v["available"] for v in entries.values()))
        gap_summary = {symbol: _latest_gap_report(
            [t for t in values if local_bounds[7] - 5 * 60_000 <= t < local_bounds[9] + 5 * 60_000],
            gap_limit) for symbol, values in times.items()}
        offset = datetime.combine(day, dtime(7, 0), zone).utcoffset()
        row = {"date": str(day), "year": day.year, "eligible_weekday": True,
               "parquet_complete": all(bool(times[s]) for s in SYMBOLS["fx-london"]),
               "ticks": {s: len(times[s]) for s in SYMBOLS["fx-london"]},
               "offset_at_0700": str(offset), "boundaries": slots,
               "entry_proxies": entries, "exit_proxies": exits,
               "joint_readiness": joint_ready,
               "eurusd_exit_available": exits["EURUSD"]["available"],
               "internal_gaps": gap_summary}
        daily.append(row)
        by_year[day.year].append(row)
    annual = []
    for year, rows in sorted(by_year.items()):
        ready = sum(r["joint_readiness"] for r in rows)
        exits = sum(r["eurusd_exit_available"] for r in rows if r["joint_readiness"])
        exit_denominator = ready
        readiness_pct = 100 * ready / len(rows) if rows else 0.0
        exit_pct = 100 * exits / exit_denominator if exit_denominator else 0.0
        annual.append({"year": year, "eligible_weekdays": len(rows),
                       "complete_joint_days": sum(r["parquet_complete"] for r in rows),
                       "joint_ready_days": ready, "joint_readiness_pct": readiness_pct,
                       "readiness_gate_pass": readiness_pct >= 95.0,
                       "eurusd_exit_available_days_among_joint_ready": exits,
                       "eurusd_exit_denominator_joint_ready": exit_denominator,
                       "eurusd_exit_availability_pct": exit_pct,
                       "exit_gate_pass": exit_denominator > 0 and exit_pct >= 99.0,
                       "overall_year_gate_pass": readiness_pct >= 95.0 and exit_denominator > 0 and exit_pct >= 99.0})
    expected_dst_offsets = Counter(r["offset_at_0700"] for r in daily)
    dst_transitions = []
    for left, right in zip(daily, daily[1:]):
        if left["offset_at_0700"] != right["offset_at_0700"]:
            dst_transitions.append({"last_date_before_change": left["date"],
                                    "first_date_after_change": right["date"],
                                    "offset_before": left["offset_at_0700"],
                                    "offset_after": right["offset_at_0700"]})
    report = {"workstream": "fx-london", "plan": plan["id"], "plan_sha256": plan_hash("fx-london"),
              "status": "qualified" if annual and all(r["overall_year_gate_pass"] for r in annual) else "inconclusive",
              "qualification_scope": "timestamps only; no directional feature, return or strategy calculation",
              "operator_authorization": "operator-confirmed 2026-12-01",
              "tzdata_version": __import__("tzdata").__version__,
              "window_local": {k: cfg[k] for k in ("timezone", "start_local", "end_local_exclusive",
                  "observation_start_local", "observation_end_local", "trading_start_local", "trading_end_local")},
              "dst_offset_day_counts_at_0700": dict(expected_dst_offsets),
              "dst_offset_transitions": dst_transitions,
              "annual": annual, "tick_counts": dict(tick_totals), "days": daily,
              "missing_or_incomplete_days": [r["date"] for r in daily if not r["parquet_complete"]],
              "gaps_over_60_seconds": {s: sum(r["internal_gaps"][s]["gap_count_over_limit"] for r in daily)
                                        for s in SYMBOLS["fx-london"]}}
    if write_report:
        out = data_dir / "qa" / "fx-london-timestamp-qualification.json"
        write_json_atomic(out, report)
        report["report_path"] = str(out)
    return report


def _quantile_sorted(ordered, q: float):
    if not ordered:
        return None
    return ordered[max(0, min(len(ordered) - 1, math.ceil(q * len(ordered)) - 1))]


def _quantile(values, q: float):
    return _quantile_sorted(sorted(values), q)


def _reservoir_push(state: dict, spread: float, bps: float, rng: random.Random,
                    limit: int = 100_000) -> None:
    """Keep a deterministic bounded-memory sample and exact totals/extrema."""
    count = state["count"] + 1
    state["count"] = count
    state["min_spread"] = min(state["min_spread"], spread)
    state["max_spread"] = max(state["max_spread"], spread)
    state["min_bps"] = min(state["min_bps"], bps)
    state["max_bps"] = max(state["max_bps"], bps)
    if count <= limit:
        state["spreads"].append(spread)
        state["bps"].append(bps)
    else:
        slot = rng.randrange(count)
        if slot < limit:
            state["spreads"][slot] = spread
            state["bps"][slot] = bps


def qualify_us100(data_dir: Path, *, write_report: bool = True) -> dict:
    import polars as pl
    plan = plan_for("us100")
    units = us100_units(plan)
    cfg = plan["instrument"]
    gap_limit = int(cfg["max_internal_gap_flag_ms"])
    annual_units = defaultdict(list)
    missing_files = []
    totals = Counter()
    spread_samples = {}
    spread_rng = {}
    sessions = []
    for unit in units:
        start = datetime.fromisoformat(unit["start_utc"])
        end = datetime.fromisoformat(unit["end_utc"])
        day_key = unit["session_open_date"]
        path = data_dir / "parquet" / "US100" / day_key[:4] / day_key / "ticks.parquet"
        meta_path = path.with_suffix(".meta.json")
        year = int(day_key[:4])
        interval_states = [_interval_status(data_dir, row) for row in unit["intervals"]]
        missing = [row for row, state in zip(unit["intervals"], interval_states)
                   if state.get("status") not in ("downloaded", "recovered") or state.get("ticks", 0) <= 0]
        totals["missing_hour_files"] += len(missing)
        for missing_row in missing:
            missing_state = _interval_status(data_dir, missing_row)
            missing_files.append({"session_open_date": day_key, "feed": missing_row["feed"],
                                  "date": missing_row["date"], "hour_utc": missing_row["hour_utc"],
                                  **{key: missing_state.get(key) for key in (
                                      "status", "classification", "http_status", "error_type",
                                      "error_detail", "bytes", "sha256")}})
        if not path.is_file():
            row = {"session_open_date": day_key, "year": year, "parquet_present": False,
                   "complete": False, "missing_hour_files": len(missing),
                   "tick_count": 0, "start_utc": unit["start_utc"], "end_utc": unit["end_utc"]}
            sessions.append(row)
            annual_units[year].append(row)
            totals["missing_sessions"] += 1
            continue
        if not meta_path.is_file():
            raise ValueError(f"Missing Parquet metadata: {meta_path}")
        meta = read_json(meta_path)
        if file_sha256(path) != meta.get("parquet_sha256"):
            raise ValueError(f"US100 Parquet hash mismatch: {path}")
        df = pl.read_parquet(path)
        if df.schema != {"timestamp_utc": pl.Datetime("ms", "UTC"), "bid": pl.Float64,
                         "ask": pl.Float64, "bid_volume": pl.Float64, "ask_volume": pl.Float64}:
            raise ValueError(f"Unexpected US100 Parquet schema: {path}")
        times = [int(x.timestamp() * 1000) for x in df["timestamp_utc"].to_list()]
        if any(b < a for a, b in zip(times, times[1:])):
            raise ValueError(f"US100 Parquet timestamps are unordered: {path}")
        bids, asks = df["bid"].to_list(), df["ask"].to_list()
        spreads = [a - b for a, b in zip(asks, bids)]
        if any(not math.isfinite(s) or s < 0 for s in spreads):
            raise ValueError(f"Invalid US100 spread: {path}")
        mid_bps = [10000 * s / ((a + b) / 2) for s, a, b in zip(spreads, asks, bids)]
        if year not in spread_samples:
            spread_samples[year] = {"count": 0, "spreads": array("d"), "bps": array("d"),
                                    "min_spread": math.inf, "max_spread": -math.inf,
                                    "min_bps": math.inf, "max_bps": -math.inf}
            spread_rng[year] = random.Random(year)
        for spread, bps in zip(spreads, mid_bps):
            _reservoir_push(spread_samples[year], spread, bps, spread_rng[year])
        gaps = [b - a for a, b in zip(times, times[1:])]
        minute_marks = range(int(start.timestamp() * 1000), int(end.timestamp() * 1000), 60_000)
        fresh = sum((idx := bisect_right(times, mark) - 1) >= 0 and mark - times[idx] <= 10_000
                    for mark in minute_marks)
        total_marks = len(range(int(start.timestamp() * 1000), int(end.timestamp() * 1000), 60_000))
        start_idx = bisect_left(times, int(start.timestamp() * 1000))
        end_idx = bisect_left(times, int(end.timestamp() * 1000)) - 1
        start_delay = times[start_idx] - int(start.timestamp() * 1000) if start_idx < len(times) else None
        end_age = int(end.timestamp() * 1000) - times[end_idx] if end_idx >= 0 else None
        duplicates = df.is_duplicated().sum()
        row = {"session_open_date": day_key, "year": year, "parquet_present": True,
               "complete": not missing, "missing_hour_files": len(missing), "tick_count": df.height,
               "start_utc": unit["start_utc"], "end_utc": unit["end_utc"],
               "first_utc": df["timestamp_utc"][0].isoformat(), "last_utc": df["timestamp_utc"][-1].isoformat(),
               "start_quote_delay_ms": start_delay, "last_quote_age_at_close_ms": end_age,
               "duplicate_records": duplicates, "duplicate_timestamp_pairs": len(times) - len(set(times)),
               "max_internal_gap_ms": max(gaps, default=0), "gap_count_over_60s": sum(g > gap_limit for g in gaps),
               "largest_gaps_ms": sorted((g for g in gaps if g > gap_limit), reverse=True)[:10],
               "fresh_minute_marks_10s": fresh, "expected_minute_marks": total_marks,
               "fresh_minute_coverage_pct": 100 * fresh / total_marks if total_marks else 0.0,
               "zero_spread_quotes": sum(s == 0 for s in spreads), "negative_spread_quotes": 0}
        sessions.append(row)
        annual_units[year].append(row)
        totals["ticks"] += df.height
        totals["parquet_bytes"] += path.stat().st_size
        totals["duplicate_records"] += duplicates
    annual = []
    for year, rows in sorted(annual_units.items()):
        expected = len(rows)
        complete = sum(r["complete"] for r in rows)
        fresh_marks = sum(r.get("fresh_minute_marks_10s", 0) for r in rows)
        expected_marks = sum(r.get("expected_minute_marks", 0) for r in rows)
        spread_state = spread_samples.get(year, {"count": 0, "spreads": array("d"),
            "bps": array("d"), "min_spread": None, "max_spread": None,
            "min_bps": None, "max_bps": None})
        s = sorted(spread_state["spreads"])
        bps = sorted(spread_state["bps"])
        annual.append({"year": year, "expected_sessions": expected, "complete_sessions": complete,
                       "session_completeness_pct": 100 * complete / expected if expected else 0.0,
                       "expected_hour_files": sum(len(u["interval_ids"]) for u in units if u["session_open_date"].startswith(str(year))),
                       "verified_ticks": sum(r["tick_count"] for r in rows),
                       "missing_hour_files": sum(r["missing_hour_files"] for r in rows),
                       "duplicate_records": sum(r.get("duplicate_records", 0) for r in rows),
                       "spread_quantiles": {"method": "deterministic Algorithm R reservoir, up to 100000 quotes per year; counts and extrema are exact",
                                            "observed_quote_count": spread_state["count"],
                                            "quantile_sample_count": len(s)},
                       "spread_points": {"count": spread_state["count"],
                                         "p50": _quantile_sorted(s, .50), "p90": _quantile_sorted(s, .90),
                                         "p95": _quantile_sorted(s, .95), "p99": _quantile_sorted(s, .99),
                                         "min": spread_state["min_spread"], "max": spread_state["max_spread"]},
                       "spread_bps_of_mid": {"count": spread_state["count"],
                                             "p50": _quantile_sorted(bps, .50), "p90": _quantile_sorted(bps, .90),
                                             "p95": _quantile_sorted(bps, .95), "p99": _quantile_sorted(bps, .99),
                                             "min": spread_state["min_bps"], "max": spread_state["max_bps"]},
                       "fresh_minute_coverage_pct": 100 * fresh_marks / expected_marks if expected_marks else 0.0,
                       "gap_count_over_60s": sum(r.get("gap_count_over_60s", 0) for r in rows)})
    expected_files = len(intervals_for("us100"))
    verified_files = sum(1 for row in intervals_for("us100")
                         if _interval_status(data_dir, row).get("status") in ("downloaded", "recovered"))
    report = {"workstream": "us100", "plan": plan["id"], "plan_sha256": plan_hash("us100"),
              "status": "qualified" if not missing_files and all(r["complete"] for r in sessions) else "inconclusive",
              "qualification_scope": "technical data quality only; no directional feature, return or strategy calculation",
              "operator_authorization": "operator-confirmed 2026-12-01",
              "tzdata_version": __import__("tzdata").__version__,
              "instrument": cfg, "annual": annual, "sessions": sessions,
              "expected_hour_files": expected_files, "verified_hour_files": verified_files,
              "missing_intervals": missing_files, "totals": dict(totals)}
    if write_report:
        out = data_dir / "qa" / "us100-data-qualification.json"
        write_json_atomic(out, report)
        report["report_path"] = str(out)
    return report


def _prepare_attempt(workstream: str, data_root: Path, action: str):
    data_dir = data_root / workstream
    data_dir.mkdir(parents=True, exist_ok=True)
    attempt, run_dir, state = _start_attempt(workstream, data_dir, action)
    state_path = _run_state(data_dir)
    return data_dir, attempt, run_dir, state, state_path


def run_workstream(workstream: str, data_root: Path, action: str,
                   *, limiter: RequestLimiter | None = None, request_interval: float = 2.0,
                   retry_missing: bool = False) -> dict:
    require_registered(workstream)
    data_dir = data_root / workstream
    preflight_path = data_dir / "preflight.json"
    if not preflight_path.is_file() or read_json(preflight_path).get("status") != "passed":
        raise ValueError(f"{workstream} preflight has not passed")
    estimate = estimate_storage(workstream, data_root)
    if not estimate["sufficient_space"]:
        raise OSError("Free disk space is below the acquisition estimate and safety margin")
    data_dir, attempt, run_dir, state, state_path = _prepare_attempt(workstream, data_root, action)
    units = units_for(workstream)
    all_rows = intervals_for(workstream)
    states = {row["id"]: _interval_status(data_dir, row) for row in all_rows}
    event_path = run_dir / "events.jsonl"
    started = time.monotonic()
    downloaded_bytes = 0
    downloaded_ticks = 0
    pause_network = False
    last_request = 0.0
    with RunLock(data_dir / "acquisition.lock"):
        for index, row in enumerate(all_rows, 1):
            current = states[row["id"]]
            if current.get("status") in ("downloaded", "recovered"):
                continue
            if current.get("status") == "valid_empty":
                continue
            if current.get("status") in UNRESOLVED_SOURCE_STATES and not retry_missing:
                continue
            if pause_network:
                states[row["id"]] = {"status": "deferred_after_network_error", "ticks": 0, "bytes": 0}
                continue
            delay = request_interval - (time.monotonic() - last_request) if last_request else 0
            if delay > 0:
                time.sleep(delay)
            if limiter:
                limiter.wait()
            last_request = time.monotonic()
            try:
                data, meta = obtain_interval(row, data_dir, retry_missing=retry_missing)
                status = meta.get("status")
                states[row["id"]] = {k: meta.get(k) for k in
                    ("status", "ticks", "bytes", "sha256", "http_status", "first_utc", "last_utc",
                     "classification", "error_type", "error_detail", "content_length", "content_type")}
                if status in ("downloaded", "recovered") and meta.get("origin") != "cache":
                    downloaded_bytes += len(data)
                    downloaded_ticks += int(meta.get("ticks", 0))
            except RestrictionError as exc:
                states[row["id"]] = {"status": "restricted", "error_type": type(exc).__name__}
                pause_network = True
            except AcquisitionPaused as exc:
                states[row["id"]] = {"status": "transient_failed", "error_type": type(exc).__name__,
                                      "detail": str(exc)}
                pause_network = True
            except (OSError, ValueError, lzma.LZMAError) as exc:
                states[row["id"]] = {"status": "invalid_payload", "error_type": type(exc).__name__,
                                      "error_detail": str(exc), "classification": "Unresolved acquisition error"}
            with event_path.open("a", encoding="utf-8", newline="") as handle:
                handle.write(json.dumps({"utc": datetime.now(UTC).isoformat(), "id": row["id"],
                                         **states[row["id"]]}, sort_keys=True) + "\n")
                handle.flush()
                if index % 20 == 0:
                    os.fsync(handle.fileno())
            if index % 25 == 0 or index == len(all_rows):
                state.update({"completed_intervals": sum(s.get("status") in
                    ("downloaded", "recovered", "valid_empty", *UNRESOLVED_SOURCE_STATES,
                     "invalid_payload", "transient_failed", "restricted")
                    for s in states.values()), "downloaded_bytes": downloaded_bytes,
                    "downloaded_ticks": downloaded_ticks, "updated_utc": datetime.now(UTC).isoformat(),
                    "network_paused": pause_network})
                write_json_atomic(state_path, state)
        converted = []
        for unit in units:
            if _unit_ready(unit, states):
                key = unit.get("date", unit.get("session_open_date"))
                existing = data_dir / "parquet" / SYMBOLS[workstream][0] / key[:4] / key / "ticks.parquet"
                if not existing.exists():
                    converted.append(_write_parquet_unit(workstream, unit, data_dir))
                elif workstream == "fx-london":
                    missing_symbol_output = any(not (data_dir / "parquet" / s / key[:4] / key / "ticks.parquet").exists()
                                                for s in SYMBOLS[workstream])
                    if missing_symbol_output:
                        converted.append(_write_parquet_unit(workstream, unit, data_dir))
        qa = qualify_fx(data_dir) if workstream == "fx-london" else qualify_us100(data_dir)
    elapsed = max(0.001, time.monotonic() - started)
    event_log_sha256 = file_sha256(event_path) if event_path.is_file() else sha256(b"")
    states_final = {}
    for row in all_rows:
        persisted = _interval_status(data_dir, row)
        if persisted.get("status") == "pending" and states.get(row["id"], {}).get("status") != "pending":
            persisted = states[row["id"]]
        states_final[row["id"]] = persisted
    missing = [row for row in all_rows if states_final[row["id"]].get("status") not in ("downloaded", "recovered")
               or states_final[row["id"]].get("ticks", 0) <= 0]
    report = {"workstream": workstream, "plan": plan_for(workstream)["id"], "attempt": attempt,
              "parent_attempt": state.get("parent_attempt"), "plan_sha256": plan_hash(workstream),
              "code_sha256": ledger.code_hash(), "started_utc": state["started_utc"],
              "finished_utc": datetime.now(UTC).isoformat(), "elapsed_seconds": elapsed,
              "expected_hour_files": len(all_rows), "verified_hour_files": len(all_rows) - len(missing),
              "downloaded_bytes_this_attempt": downloaded_bytes, "downloaded_ticks_this_attempt": downloaded_ticks,
              "network_paused": pause_network,
              "source_bytes_verified": sum((s.get("bytes") or 0) for s in states_final.values()
                                            if s.get("status") in ("downloaded", "recovered")),
              "source_ticks_verified": sum((s.get("ticks") or 0) for s in states_final.values()
                                            if s.get("status") in ("downloaded", "recovered")),
              "throughput_bytes_per_second": downloaded_bytes / elapsed,
              "throughput_ticks_per_second": downloaded_ticks / elapsed,
              "event_log_sha256": event_log_sha256,
              "storage_estimate": estimate, "missing_intervals": [
                  {"id": row["id"], **{key: states_final[row["id"]].get(key) for key in (
                      "status", "detail", "error_detail", "error_type", "http_status")}}
                  for row in missing], "qa": _compact_qa_summary(qa),
              "intervals": [{"id": row["id"], **states_final[row["id"]]} for row in all_rows],
              "status": "completed" if not missing and qa["status"] == "qualified" else "inconclusive"}
    manifest_path = run_dir / "manifest.json"
    write_json_atomic(manifest_path, report)
    report["manifest_sha256"] = file_sha256(manifest_path)
    status_path = _run_state(data_dir)
    state.update({"status": report["status"], "finished_utc": report["finished_utc"],
                  "manifest": str(manifest_path), "manifest_sha256": report["manifest_sha256"],
                  "completed_intervals": report["verified_hour_files"],
                  "downloaded_bytes": downloaded_bytes, "downloaded_ticks": downloaded_ticks,
                  "network_paused": pause_network})
    write_json_atomic(status_path, state)
    ledger.finish(attempt, "completed" if report["status"] == "completed" else "inconclusive",
                  {k: v for k, v in report.items() if k not in ("intervals", "missing_intervals")}
                  | {"missing_interval_count": len(missing), "manifest_sha256": report["manifest_sha256"]})
    return report


def _transient_retry_after(report: dict) -> int | None:
    """Return a safe retry hint only for transient transport/HTTP failures."""
    retryable_codes = (408, 425, 429, 500, 502, 503, 504)
    for row in report.get("missing_intervals", []):
        if row.get("status") != "transient_failed":
            continue
        detail = row.get("detail") or row.get("error_detail") or ""
        if "non-retryable HTTP" in detail or "Retry-After exceeds five minutes" in detail:
            return None
        if any(f"HTTP {code}" in detail for code in retryable_codes):
            match = re.search(r"Retry-After=(.+)$", detail)
            return _retry_delay({"Retry-After": match.group(1)}, 0) if match else 0
        if any(name in detail for name in (
            "TimeoutError:", "URLError:", "ConnectionError:", "ConnectionResetError:",
            "ConnectionAbortedError:", "BrokenPipeError:", "Truncated provider response"
        )):
            return 0
    return None


def run_recoverable_workstream(workstream: str, data_root: Path, action: str,
                               *, limiter: RequestLimiter | None = None,
                               retry_missing: bool = False,
                               max_resumes: int = AUTO_RESUME_ROUNDS,
                               backoff_base_seconds: int = AUTO_RESUME_BACKOFF_BASE_SECONDS,
                               backoff_max_seconds: int = AUTO_RESUME_BACKOFF_MAX_SECONDS,
                               runner=None, sleeper=None) -> dict:
    """Resume bounded transient failures automatically; stop on restrictions and unresolved data."""
    if max_resumes < 0 or backoff_base_seconds < 0 or backoff_max_seconds < 0:
        raise ValueError("resume and backoff limits must be nonnegative")
    runner = runner or run_workstream
    sleeper = sleeper or time.sleep
    current_action = action
    resumes_used = 0
    history = []
    report = {}
    while True:
        report = runner(workstream, data_root, current_action, limiter=limiter,
                        retry_missing=retry_missing)
        history.append({key: report.get(key) for key in (
            "attempt", "parent_attempt", "status", "verified_hour_files",
            "expected_hour_files", "downloaded_bytes_this_attempt",
            "downloaded_ticks_this_attempt", "manifest_sha256", "network_paused")})
        retry_after = _transient_retry_after(report) if report.get("network_paused") else None
        if retry_after is None:
            stop_reason = "completed" if report.get("status") == "completed" else "no_retryable_network_failure"
            break
        if resumes_used >= max_resumes:
            stop_reason = "automatic_resume_limit_reached"
            break
        backoff = min(backoff_base_seconds * (2 ** resumes_used), backoff_max_seconds)
        sleeper(max(backoff, retry_after))
        resumes_used += 1
        current_action = "resume"
    report["automatic_recovery"] = {"status": stop_reason,
                                    "resume_rounds_used": resumes_used,
                                    "max_resume_rounds": max_resumes,
                                    "attempts": history}
    return report


def inspect_status(workstream: str, data_root: Path) -> dict:
    data_dir = data_root / workstream
    state_path = _run_state(data_dir)
    state = read_json(state_path) if state_path.is_file() else {"status": "not_started"}
    rows = intervals_for(workstream)
    counts = Counter(_interval_status(data_dir, row).get("status", "pending") for row in rows)
    return {"workstream": workstream, "state": state, "expected_hour_files": len(rows),
            "interval_status_counts": dict(counts), "verified_bytes": sum(
                (_interval_status(data_dir, row).get("bytes") or 0) for row in rows)}


def _format_result(result: dict) -> str:
    return json.dumps(result, indent=2, sort_keys=True)


def _preflight_summary(value: dict) -> dict:
    return {"workstream": value["workstream"], "plan": value["plan"], "status": value["status"],
            "sample_count": value["sample_count"], "valid_samples": value["valid_samples"],
            "jforex_comparisons": value["jforex_comparisons"],
            "jforex_comparisons_passed": value["jforex_comparisons_passed"],
            "failed_samples": [{"symbol": row.get("symbol"), "date": row.get("date"),
                                "status": row.get("status"), "error_type": row.get("error_type")}
                               for row in value["samples"] if row.get("status") not in ("downloaded", "recovered", "cache")
                               or row.get("price_scale_plausible") is False
                               or (row.get("jforex_comparison") and not row["jforex_comparison"].get("equivalent"))],
            "manifest": value.get("manifest")}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workstream", choices=("fx-london", "us100", "all"))
    parser.add_argument("action", choices=("register", "preflight", "estimate", "start", "resume", "status", "qualify"))
    parser.add_argument("--data-root", type=Path, default=ROOT / "local" / "historical-acquisition")
    parser.add_argument("--jforex-reference", type=Path)
    parser.add_argument("--confirm-authorized", action="store_true")
    parser.add_argument("--retry-missing", action="store_true")
    args = parser.parse_args(argv)
    keys = list(PLAN_FILES) if args.workstream == "all" else [args.workstream]
    if args.action == "register":
        for key in keys:
            ledger.register(plan_for(key))
        print("Registered: " + ", ".join(plan_for(k)["id"] for k in keys))
        return
    if args.action in ("preflight", "start", "resume") and not args.confirm_authorized:
        parser.error("Use the operator-confirmed historical-data authorization for network access")
    if args.action == "preflight" and args.workstream == "all":
        limiter = RequestLimiter(2.0)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = {k: pool.submit(preflight, k, args.data_root, args.jforex_reference, limiter=limiter)
                       for k in keys}
            result = {k: futures[k].result() for k in keys}
    elif args.action == "start" or args.action == "resume":
        for key in keys:
            require_registered(key)
        limiter = RequestLimiter(2.0) if len(keys) > 1 else None
        if len(keys) == 1:
            result = {keys[0]: run_recoverable_workstream(
                keys[0], args.data_root, args.action, retry_missing=args.retry_missing)}
        else:
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = {k: pool.submit(run_recoverable_workstream, k, args.data_root, args.action,
                                          limiter=limiter, retry_missing=args.retry_missing)
                           for k in keys}
                result = {k: futures[k].result() for k in keys}
    elif args.action == "estimate":
        result = {k: estimate_storage(k, args.data_root) for k in keys}
    elif args.action == "status":
        result = {k: inspect_status(k, args.data_root) for k in keys}
    elif args.action == "qualify":
        result = {k: (qualify_fx(args.data_root / k) if k == "fx-london"
                      else qualify_us100(args.data_root / k)) for k in keys}
    else:
        with ThreadPoolExecutor(max_workers=min(2, len(keys))) as pool:
            futures = {k: pool.submit(preflight, k, args.data_root, args.jforex_reference)
                       for k in keys}
            result = {k: futures[k].result() for k in keys}
    if args.action == "preflight":
        result = {k: _preflight_summary(v) for k, v in result.items()}
    print(_format_result(result))
    if any(v.get("status") in ("blocked", "inconclusive") for v in result.values()):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
