"""Headless, discovery-only Dukascopy BI5 acquisition and technical QA."""
from __future__ import annotations

import argparse
from array import array
import csv
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict, deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import contextmanager
from datetime import UTC, date, datetime, time as dtime, timedelta
from email.utils import parsedate_to_datetime
from functools import lru_cache
from importlib.resources import files
import hashlib
import http.client
import io
import json
import lzma
import math
import os
from pathlib import Path
import random
import re
import shutil
import socket
import ssl
import struct
import threading
import time
from urllib.parse import urljoin, urlsplit, urlunsplit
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
BI5_ENDPOINT = "https://datafeed.dukascopy.com/datafeed"
REQUEST_DEADLINE_SECONDS = 30
READ_IDLE_SECONDS = 3
HEARTBEAT_SECONDS = 2
RATE_WINDOW_SECONDS = 60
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


class WorkstreamStopped(RuntimeError):
    """A shared stop signal requested a safe acquisition checkpoint."""


class EndpointError(URLError):
    """The provider redirected outside the approved HTTPS endpoint."""

    def __init__(self, status, target):
        super().__init__(f"Unexpected BI5 redirect (HTTP {status}) to {target}")
        self.status = status


class StopFileEvent:
    """Cross-process pause request checked before scheduling each HTTP request."""
    def __init__(self, path: Path):
        self.path = path

    def is_set(self) -> bool:
        return self.path.is_file()


def request_acquisition_pause(data_root: Path) -> Path:
    path = data_root / ".acquisition-pause.request"
    write_json_atomic(path, {"requested_utc": datetime.now(UTC).isoformat(),
                             "action": "checkpoint_and_pause"})
    return path


def _available_memory_bytes() -> int:
    """Return currently available physical memory without adding a dependency."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        status = MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return int(status.ullAvailPhys)
    else:
        try:
            return int(os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE"))
        except (ValueError, OSError, AttributeError):
            pass
    return 4 * 1024**3


def acquisition_worker_capacity() -> int:
    """Bound workers by logical CPUs and a conservative 1 GiB per in-flight tick file."""
    cpu_capacity = max(1, os.cpu_count() or 1)
    memory_capacity = max(1, _available_memory_bytes() // (1024**3))
    return max(1, min(cpu_capacity, memory_capacity))


class _SocketDeadline:
    """Interrupt socket reads even if bytes keep arriving within the idle timeout."""

    def __init__(self, sock, seconds):
        self.expired = threading.Event()
        self.timer = threading.Timer(seconds, self._interrupt, args=(sock,))
        self.timer.daemon = True
        self.timer.start()

    def _interrupt(self, sock):
        self.expired.set()
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def close(self):
        self.timer.cancel()
        self.timer.join()


class _PooledResponse:
    def __init__(self, response, owner, connection, deadline):
        self._response = response
        self._owner = owner
        self._connection = connection
        self._deadline = deadline
        self.status = response.status
        self.headers = response.headers

    def read(self, size=-1):
        try:
            data = self._response.read(size)
        except (OSError, http.client.HTTPException) as exc:
            if self._deadline.expired.is_set():
                raise TimeoutError("BI5 response exceeded its request deadline") from exc
            raise
        if self._deadline.expired.is_set():
            raise TimeoutError("BI5 response exceeded its request deadline")
        return data

    def __enter__(self):
        return self

    def __exit__(self, exc_type, *_exc):
        self._deadline.close()
        if exc_type is not None or not self._response.isclosed() or not self._owner.reuse:
            self._owner._discard(self._connection)
        self._response.close()
        return False


class PersistentHTTPTransport:
    """Thread-local HTTPS keep-alive connections for the direct BI5 endpoint."""
    ALLOWED_DOMAIN = "dukascopy.com"
    def __init__(self, *, reuse=True):
        self.reuse = reuse
        self._local = threading.local()
        self._ssl_context = ssl.create_default_context()
        self._stats_lock = threading.Lock()
        self._stats = {"connections_created": 0, "connections_reused": 0,
                       "connections_discarded": 0, "redirects_rejected": 0}

    def _discard(self, connection=None):
        current = getattr(self._local, "connection", None)
        if current is not None and (connection is None or current is connection):
            try:
                current.close()
            finally:
                self._local.connection = None
                self._local.origin = None
                with self._stats_lock:
                    self._stats["connections_discarded"] += 1

    def _connection(self, parsed, timeout):
        if (parsed.scheme != "https" or not parsed.hostname
                or not (parsed.hostname == self.ALLOWED_DOMAIN
                        or parsed.hostname.endswith("." + self.ALLOWED_DOMAIN))
                or parsed.port not in (None, 443)):
            raise URLError("Historical BI5 transport only permits HTTPS Dukascopy hosts")
        origin = (parsed.hostname.lower(), parsed.port or 443)
        connection = getattr(self._local, "connection", None)
        if connection is None or getattr(self._local, "origin", None) != origin:
            self._discard()
            connection = http.client.HTTPSConnection(
                origin[0], origin[1], timeout=timeout, context=self._ssl_context)
            self._local.connection = connection
            self._local.origin = origin
            with self._stats_lock:
                self._stats["connections_created"] += 1
        elif connection.sock is not None:
            connection.sock.settimeout(timeout)
            with self._stats_lock:
                self._stats["connections_reused"] += 1
        return connection

    def __call__(self, request, timeout=REQUEST_DEADLINE_SECONDS):
        started = time.monotonic()
        url = request.full_url
        parsed = urlsplit(url)
        connection = self._connection(parsed, min(10, timeout))
        path = urlunsplit(("", "", parsed.path or "/", parsed.query, ""))
        headers = dict(request.header_items())
        headers["Connection"] = "keep-alive" if self.reuse else "close"
        deadline = None
        response = None
        try:
            if connection.sock is None:
                connection.connect()
            remaining = timeout - (time.monotonic() - started)
            if remaining <= 0:
                raise TimeoutError("BI5 connection exceeded its request deadline")
            # Winsock shutdown may leave a pending select asleep until the idle timeout.
            connection.sock.settimeout(min(READ_IDLE_SECONDS, remaining))
            deadline = _SocketDeadline(connection.sock, remaining)
            connection.request(request.get_method(), path, body=request.data, headers=headers)
            response = connection.getresponse()
            if deadline.expired.is_set():
                raise TimeoutError("BI5 headers exceeded their request deadline")
            if 300 <= response.status < 400:
                location = response.getheader("Location")
                try:
                    target = urlsplit(urljoin(url, location)) if location else None
                    origin = f"{target.scheme}://{target.hostname}" if target else "(missing Location)"
                except ValueError:
                    origin = "(invalid Location)"
                with self._stats_lock:
                    self._stats["redirects_rejected"] += 1
                raise EndpointError(response.status, origin)
            if response.status != 200:
                raise HTTPError(url, response.status, response.reason, response.headers,
                                io.BytesIO())
            return _PooledResponse(response, self, connection, deadline)
        except BaseException as exc:
            if deadline:
                deadline.close()
            if response is not None:
                response.close()
            self._discard(connection)
            if deadline and deadline.expired.is_set() and not isinstance(exc, TimeoutError):
                raise TimeoutError("BI5 request exceeded its request deadline") from exc
            raise

    def snapshot(self):
        with self._stats_lock:
            return dict(self._stats)


class AdaptiveRequestController:
    """AIMD concurrency controller with no fixed request-rate ceiling."""
    def __init__(self, worker_cap: int | None = None, *, healthy_window: int = 12,
                 paced=False, cooldown_path: Path | None = None):
        self.worker_cap = max(1, int(worker_cap or acquisition_worker_capacity()))
        self.healthy_window = max(1, int(healthy_window))
        self.concurrency = min(2, self.worker_cap) if paced else 1
        self.in_flight = 0
        self._condition = threading.Condition()
        self._healthy = 0
        self._failure_streak = 0
        self._cooldown_until = 0.0
        self._provider_until = 0.0
        self._cooldown_reason = None
        self._cooldown_path = cooldown_path
        self._paced = paced
        self._next_start = 0.0
        self._started = time.monotonic()
        self._last_verified = None
        self._last_failure = None
        self._active = {}
        self._recent_starts = deque()
        self._recent_verified = deque()
        if cooldown_path and cooldown_path.is_file():
            saved = read_json(cooldown_path)
            remaining = (datetime.fromisoformat(saved["until_utc"]) - datetime.now(UTC)).total_seconds()
            if remaining > 0:
                self._provider_until = self._cooldown_until = self._started + remaining
                self._cooldown_reason = saved["reason"]
        self._restricted = False
        self._metrics = {
            "requests_started": 0, "responses": 0, "verified_intervals": 0,
            "verified_bytes": 0, "verified_ticks": 0, "retryable_errors": 0,
            "other_errors": 0, "retries": 0, "status_counts": Counter(),
            "latency_ms": deque(maxlen=4096), "latency_ms_total": 0.0,
            "network_wait_seconds": 0.0, "peak_concurrency": 1,
        }

    @property
    def restricted(self):
        with self._condition:
            return self._restricted

    def acquire(self, stop_event=None, *, interval_id=None, retry=False) -> float:
        queued_at = time.monotonic()
        with self._condition:
            while True:
                if self._restricted:
                    raise RestrictionError("Acquisition stopped after an explicit provider restriction")
                if stop_event is not None and stop_event.is_set():
                    raise WorkstreamStopped("A safe acquisition checkpoint was requested")
                now = time.monotonic()
                cooldown = max(0.0, max(self._cooldown_until, self._next_start) - now)
                if self.in_flight < self.concurrency and cooldown <= 0:
                    if self._paced or self.concurrency == 1:
                        self._next_start = now + 2.0
                    self.in_flight += 1
                    self._active[threading.get_ident()] = (interval_id, now, retry)
                    self._recent_starts.append(now)
                    self._metrics["requests_started"] += 1
                    if retry:
                        self._metrics["retries"] += 1
                    self._metrics["network_wait_seconds"] += max(0.0, now - queued_at)
                    self._metrics["peak_concurrency"] = max(
                        self._metrics["peak_concurrency"], self.in_flight)
                    return now
                self._condition.wait(timeout=min(0.5, cooldown) if cooldown else 0.5)

    def complete(self, started: float, *, status=None, outcome="verified",
                  verified_bytes=0, verified_ticks=0, retry_after=None, latency_ms=None, detail=None):
        now = time.monotonic()
        latency_ms = max(0.0, (now - started) * 1000.0 if latency_ms is None else latency_ms)
        with self._condition:
            self.in_flight = max(0, self.in_flight - 1)
            active = self._active.pop(threading.get_ident(), None)
            self._metrics["responses"] += 1
            self._metrics["latency_ms"].append(latency_ms)
            self._metrics["latency_ms_total"] += latency_ms
            self._metrics["status_counts"][str(status if status is not None else "network_error")] += 1
            if outcome not in ("verified", "no_data"):
                self._last_failure = {"at_utc": datetime.now(UTC).isoformat(),
                                      "interval": active[0] if active else None,
                                      "http_status": status, "detail": detail}
            if outcome in ("verified", "no_data"):
                if outcome == "verified":
                    if now >= self._cooldown_until and started >= self._cooldown_until:
                        self._healthy += 1
                        self._failure_streak = 0
                        if self._healthy >= self.healthy_window and not self._paced:
                            self.concurrency = min(self.worker_cap, self.concurrency + 1)
                            self._healthy = 0
                    self._last_verified = now
                    self._recent_verified.append(now)
                    self._metrics["verified_intervals"] += 1
                    self._metrics["verified_bytes"] += int(verified_bytes)
                    self._metrics["verified_ticks"] += int(verified_ticks)
            elif outcome == "restricted":
                self._restricted = True
                self._metrics["other_errors"] += 1
            elif outcome == "retryable":
                self._healthy = 0
                self._failure_streak += 1
                self._metrics["retryable_errors"] += 1
                self.concurrency = max(1, self.concurrency // 2)
                delay = (max(0.0, float(retry_after)) if retry_after is not None
                         else min(300.0, 60.0 * 2 ** min(3, self._failure_streak - 1)) if status == 429
                         else min(30.0, float(2 ** min(5, self._failure_streak - 1))))
                self._cooldown_until = max(self._cooldown_until, now + delay)
                if retry_after is not None or status == 429:
                    if now + delay > self._provider_until:
                        self._provider_until = now + delay
                        self._cooldown_reason = f"HTTP {status}"
                        if self._cooldown_path:
                            write_json_atomic(self._cooldown_path, {
                                "until_utc": (datetime.now(UTC) + timedelta(seconds=delay)).isoformat(),
                                "reason": self._cooldown_reason})
            else:
                self._healthy = 0
                self._metrics["other_errors"] += 1
            self._condition.notify_all()
        return {"latency_ms": latency_ms,
                "retry_delay_seconds": delay if outcome == "retryable" else 0.0}

    def snapshot(self):
        with self._condition:
            now = time.monotonic()
            for samples in (self._recent_starts, self._recent_verified):
                while samples and now - samples[0] > RATE_WINDOW_SECONDS:
                    samples.popleft()
            rate_duration = max(1.0, min(RATE_WINDOW_SECONDS, now - self._started))
            active = [{"interval": interval_id, "elapsed_s": round(now - start, 3),
                       "retry": retry} for interval_id, start, retry in self._active.values()]
            cooldown = max(0.0, self._cooldown_until - now)
            latencies = sorted(self._metrics["latency_ms"])
            def percentile(p):
                if not latencies:
                    return None
                return round(latencies[min(len(latencies) - 1,
                                           int((len(latencies) - 1) * p))], 3)
            result = {key: value for key, value in self._metrics.items()
                      if key not in ("status_counts", "latency_ms")}
            result.update({"status_counts": dict(self._metrics["status_counts"]),
                           "latency_sample_count": len(latencies),
                           "latency_p50_ms": percentile(.50),
                           "latency_p95_ms": percentile(.95),
                           "current_concurrency": self.concurrency,
                           "concurrency_cap_local_hardware": self.worker_cap,
                           "in_flight": self.in_flight,
                           "active_requests": active,
                           "last_failure": self._last_failure,
                           "rate_window_seconds": round(rate_duration, 3),
                           "requests_per_second": len(self._recent_starts) / rate_duration,
                           "verified_intervals_per_second": len(self._recent_verified) / rate_duration,
                           "seconds_since_last_success": (now - self._last_verified
                                                          if self._last_verified is not None else None),
                           "cooldown_seconds_remaining": cooldown,
                           "provider_cooldown_seconds_remaining": max(0.0, self._provider_until - now),
                           "provider_cooldown_reason": self._cooldown_reason if now < self._provider_until else None,
                           "stall_detected": any(a["elapsed_s"] > REQUEST_DEADLINE_SECONDS for a in active)
                                             or (not cooldown and not self._restricted
                                                 and now - (self._last_verified or self._started) >= 120),
                           "provider_restricted": self._restricted})
            return result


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
            "url": (f"{BI5_ENDPOINT}/{feed}/{parsed.year}/"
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
    return decode_tick_records(lzma.decompress(data), symbol, day, hour)


def decode_tick_records(raw: bytes, symbol: str, day: str, hour: int) -> list[tuple]:
    """Decode native JForex tick records or the decompressed BI5 record stream."""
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


def jforex_source_paths(data_dir: Path, row: dict) -> tuple[Path, Path]:
    native = data_dir / "jforex-native" / row["feed"] / row["date"] / f"{row['hour_utc']:02}.ticks"
    return native, native.with_suffix(".meta.json")


def load_jforex_source(data_dir: Path, row: dict) -> tuple[bytes, dict] | None:
    payload, sidecar = jforex_source_paths(data_dir, row)
    if not sidecar.is_file():
        return None
    meta = read_json(sidecar)
    if (meta.get("source_format") != "jforex_native_tick_records"
            or meta.get("interval") != row["id"]
            or meta.get("source") not in ("jforex_desktop_cache", "jforex_standalone_sdk", "jforex_desktop_export")
            or meta.get("status") != "downloaded"
            or not meta.get("ticks", 0) > 0):
        raise ValueError(f"Invalid native JForex provenance: {sidecar}")
    data = payload.read_bytes()
    if len(data) != meta.get("bytes") or sha256(data) != meta.get("sha256"):
        raise ValueError(f"Existing native JForex tick hash mismatch: {payload}")
    return data, meta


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


def _retry_after_seconds(headers) -> float | None:
    value = headers.get("Retry-After") if headers else None
    if not value:
        return None
    try:
            seconds = float(value)
            return max(0.0, seconds) if math.isfinite(seconds) else None
    except (TypeError, ValueError):
        try:
            until = parsedate_to_datetime(value)
            if until.tzinfo is None:
                until = until.replace(tzinfo=UTC)
            return max(0.0, (until - datetime.now(UTC)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return None


def obtain_interval(row: dict, data_dir: Path, *, opener=urlopen,
                    sleeper=time.sleep, attempts: int = 5,
                    retry_missing: bool = False,
                    controller: AdaptiveRequestController | None = None,
                    transport: PersistentHTTPTransport | None = None,
                    telemetry: dict | None = None,
                    stop_event=None) -> tuple[bytes, dict]:
    telemetry = telemetry if telemetry is not None else {
        "attempt_count": 0, "retry_count": 0, "request_latency_ms": [],
        "http_statuses": [], "retry_delays_seconds": []}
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
        if stop_event is not None and stop_event.is_set():
            raise WorkstreamStopped("A safe acquisition checkpoint was requested")
        request = Request(row["url"], headers={"User-Agent": "GoldEdge historical BI5 collector"})
        started = (controller.acquire(stop_event, interval_id=row["id"], retry=attempt > 0)
                   if controller else time.monotonic())
        telemetry["attempt_count"] += 1
        if attempt:
            telemetry["retry_count"] += 1
        attempt_status = None
        lease_active = controller is not None

        def finish_request(*, status=None, outcome="error", verified_bytes=0,
                           verified_ticks=0, retry_after=None, latency_ms=None, detail=None):
            nonlocal lease_active
            if not lease_active:
                return None
            lease_active = False
            return controller.complete(started, status=status, outcome=outcome,
                verified_bytes=verified_bytes, verified_ticks=verified_ticks,
                retry_after=retry_after, latency_ms=latency_ms, detail=detail)

        try:
            selected_opener = transport if transport is not None else opener
            with selected_opener(request, timeout=REQUEST_DEADLINE_SECONDS) as response:
                data = response.read(MAX_COMPRESSED_BYTES + 1)
                response_latency_ms = (time.monotonic() - started) * 1000.0
                headers = response.headers
                attempt_status = getattr(response, "status", 200)
                telemetry["http_statuses"].append(attempt_status)
                if len(data) > MAX_COMPRESSED_BYTES:
                    finish_request(status=attempt_status, outcome="invalid",
                                   latency_ms=response_latency_ms)
                    raise ValueError("Provider response exceeds configured size limit")
                declared = headers.get("Content-Length") if headers else None
                if declared and int(declared) != len(data):
                    raise AcquisitionPaused("Truncated provider response")
                try:
                    validation_started = time.monotonic()
                    parsed = _validate_payload(data, row)
                    telemetry["decode_validation_ms"] = telemetry.get("decode_validation_ms", 0.0) + (
                        (time.monotonic() - validation_started) * 1000.0)
                except (ValueError, lzma.LZMAError) as exc:
                    telemetry["decode_validation_ms"] = telemetry.get("decode_validation_ms", 0.0) + (
                        (time.monotonic() - validation_started) * 1000.0)
                    result = finish_request(status=attempt_status,
                        outcome="no_data" if not data else "invalid",
                        latency_ms=response_latency_ms)
                    latency = (result["latency_ms"] if result else response_latency_ms)
                    telemetry["request_latency_ms"].append(round(latency, 3))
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
                            "parser_version": PARSER_VERSION,
                            "transport": {k: v for k, v in telemetry.items()}}
                    write_json_atomic(meta_path, meta)
                    return b"", meta
                telemetry["request_latency_ms"].append(round(response_latency_ms, 3))
                meta = {**parsed, "url": row["url"], "http_status": getattr(response, "status", 200),
                        "etag": headers.get("ETag") if headers else None,
                        "last_modified": headers.get("Last-Modified") if headers else None,
                        "downloaded_utc": datetime.now(UTC).isoformat(),
                        "parser_version": PARSER_VERSION,
                        "transport": {k: v for k, v in telemetry.items()}}
                if meta["status"] == "valid_empty":
                    meta["classification"] = "Valid empty BI5 payload; not classified as a market closure"
                raw, meta_path = raw_paths(data_dir, row)
                raw.parent.mkdir(parents=True, exist_ok=True)
                if raw.exists() or meta_path.exists():
                    raise ValueError("Refusing to overwrite an existing BI5 interval")
                tmp = raw.with_name(raw.name + ".download-" + uuid4().hex + ".part")
                persist_started = time.monotonic()
                try:
                    with tmp.open("xb") as handle:
                        handle.write(data)
                        handle.flush()
                        os.fsync(handle.fileno())
                    os.replace(tmp, raw)
                finally:
                    if tmp.exists():
                        tmp.unlink()
                telemetry["atomic_write_ms"] = telemetry.get("atomic_write_ms", 0.0) + (
                    (time.monotonic() - persist_started) * 1000.0)
                write_json_atomic(meta_path, meta)
                finish_request(status=attempt_status,
                    outcome="no_data" if meta["status"] == "valid_empty" else "verified",
                    verified_bytes=len(data) if meta["status"] == "downloaded" else 0,
                    verified_ticks=meta.get("ticks", 0), latency_ms=response_latency_ms)
                return data, {**meta, "origin": "download"}
        except EndpointError as exc:
            telemetry["http_statuses"].append(exc.status)
            finish_request(status=exc.status, outcome="restricted", detail=str(exc))
            raise RestrictionError(str(exc)) from exc
        except HTTPError as exc:
            telemetry["http_statuses"].append(exc.code)
            retry_after_seconds = _retry_after_seconds(exc.headers)
            if exc.code == 404:
                result = finish_request(status=404, outcome="no_data")
                if result:
                    telemetry["request_latency_ms"].append(round(result["latency_ms"], 3))
                meta = {"status": "not_found_unverified", "http_status": 404,
                        "url": row["url"], "observed_utc": datetime.now(UTC).isoformat(),
                        "classification": "Provider returned 404; not classified as a market closure",
                        "transport": {k: v for k, v in telemetry.items()}}
                _, meta_path = raw_paths(data_dir, row)
                meta_path.parent.mkdir(parents=True, exist_ok=True)
                write_json_atomic(meta_path, meta)
                return b"", meta
            if exc.code in (401, 403):
                result = finish_request(status=exc.code, outcome="restricted", detail=exc.reason)
                if result:
                    telemetry["request_latency_ms"].append(round(result["latency_ms"], 3))
                raise RestrictionError(f"Provider access returned HTTP {exc.code}; stopped without bypass") from exc
            if exc.code not in (408, 425, 429, 500, 502, 503, 504):
                result = finish_request(status=exc.code, outcome="error", detail=exc.reason)
                if result:
                    telemetry["request_latency_ms"].append(round(result["latency_ms"], 3))
                raise AcquisitionPaused(f"Provider returned non-retryable HTTP {exc.code}") from exc
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            last_error = f"HTTP {exc.code}" + (f"; Retry-After={retry_after}" if retry_after else "")
            if controller:
                result = finish_request(status=exc.code, outcome="retryable",
                                        retry_after=retry_after_seconds, detail=last_error)
                telemetry["request_latency_ms"].append(round(result["latency_ms"], 3))
                delay = result["retry_delay_seconds"]
            else:
                delay = _retry_delay(exc.headers, attempt)
        except (URLError, TimeoutError, ConnectionError, OSError,
                http.client.HTTPException, AcquisitionPaused) as exc:
            if attempt_status is None:
                telemetry["http_statuses"].append(None)
            last_error = type(exc).__name__ + ": " + str(exc)
            if controller:
                result = finish_request(status=attempt_status, outcome="retryable", detail=last_error)
                telemetry["request_latency_ms"].append(round(result["latency_ms"], 3))
                delay = result["retry_delay_seconds"]
            else:
                delay = min(60, 2 ** attempt)
        finally:
            if lease_active:
                result = finish_request(status=attempt_status, outcome="error")
                telemetry["request_latency_ms"].append(round(result["latency_ms"], 3))
        if attempt + 1 < attempts:
            telemetry["retry_delays_seconds"].append(float(delay))
            if not controller:
                sleeper(delay)
    raise AcquisitionPaused(f"Bounded retries exhausted for {row['url']}: {last_error}")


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
              *, controller: AdaptiveRequestController | None = None) -> dict:
    require_registered(workstream)
    data_dir = data_root / workstream
    samples = preflight_samples(workstream)
    report = {"workstream": workstream, "plan": plan_for(workstream)["id"],
              "plan_sha256": plan_hash(workstream), "started_utc": datetime.now(UTC).isoformat(),
              "source_endpoint": BI5_ENDPOINT + "/{feed}/{year}/{month-1}/{day}/{hour}h_ticks.bi5",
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
    controller = controller or AdaptiveRequestController(worker_cap=1, paced=True,
        cooldown_path=data_root / "provider-cooldown.json")
    transport = PersistentHTTPTransport(reuse=False)
    for row in samples:
        try:
            data, meta = obtain_interval(row, data_dir, controller=controller, transport=transport,
                                         stop_event=StopFileEvent(data_root / ".acquisition-pause.request"))
            result = {k: row[k] for k in ("symbol", "feed", "date", "hour_utc", "url")}
            result["url"] = meta.get("url", row["url"])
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
        "request_endpoint": BI5_ENDPOINT,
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
        native = load_jforex_source(data_dir, row)
        return native[1] if native else None
    value = read_json(meta)
    if value.get("status") in ("downloaded", "valid_empty", "recovered"):
        if not raw.is_file() or file_sha256(raw) != value.get("sha256"):
            raise ValueError(f"Existing raw data hash mismatch: {raw}")
    if value.get("status") in UNRESOLVED_SOURCE_STATES:
        native = load_jforex_source(data_dir, row)
        if native is not None and native[1]["source"] == "jforex_desktop_export":
            return native[1]
    return value


def _interval_status(data_dir: Path, row: dict) -> dict:
    meta = _meta_for(data_dir, row)
    if meta is None:
        return {"status": "pending", "ticks": 0, "bytes": 0}
    result = {k: meta.get(k) for k in ("status", "ticks", "bytes", "sha256", "http_status",
                                     "first_utc", "last_utc", "classification", "error_type",
                                     "error_detail", "content_length", "content_type")}
    if meta.get("source_format"):
        result.update(source=meta["source"], source_format=meta["source_format"])
    return result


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
        decoder = decode_bi5
        if cached is None:
            cached = load_jforex_source(data_dir, row)
            decoder = decode_tick_records
        elif cached[1].get("status") in UNRESOLVED_SOURCE_STATES:
            native = load_jforex_source(data_dir, row)
            if native is None or native[1]["source"] != "jforex_desktop_export":
                continue
            cached, decoder = native, decode_tick_records
        if cached is None or cached[1].get("status") == "not_found_unverified":
            continue
        data, _ = cached
        for tick in decoder(data, row["symbol"], row["date"], row["hour_utc"]):
            if start <= tick[0] < end:
                result[row["symbol"]].append(tick)
    for symbol, ticks in result.items():
        if any(b[0] < a[0] for a, b in zip(ticks, ticks[1:])):
            raise ValueError(f"Nonchronological merged source for {symbol} {unit['id']}")
    return result


def _write_parquet_unit(workstream: str, unit: dict, data_dir: Path, *, frames=None) -> dict:
    import polars as pl
    rows_by_symbol = _rows_for_unit(unit, data_dir) if frames is None else None
    symbols = SYMBOLS[workstream]
    if frames is None and any(not rows_by_symbol.get(symbol) for symbol in symbols):
        raise ValueError(f"No in-window quotes for {unit['id']}")
    if frames is not None and any(symbol not in frames or frames[symbol].is_empty() for symbol in symbols):
        raise ValueError(f"No in-window quotes for {unit['id']}")
    key = unit.get("date", unit.get("session_open_date"))
    result = {"id": unit["id"], "start_utc": unit["start_utc"], "end_utc": unit["end_utc"],
              "symbols": {}}
    for symbol in symbols:
        if frames is not None:
            df = frames[symbol]
        else:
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
            if target.exists():
                if not df.equals(pl.read_parquet(target)):
                    raise ValueError(f"Refusing to overwrite conflicting Parquet: {target}")
                tmp.unlink()
            else:
                os.replace(tmp, target)
            digest = file_sha256(target)
            row_meta = {"unit": unit["id"], "symbol": symbol, "ticks": df.height,
                        "first_utc": df["timestamp_utc"][0].isoformat(),
                        "last_utc": df["timestamp_utc"][-1].isoformat(),
                        "parquet_bytes": target.stat().st_size, "parquet_sha256": digest,
                        "raw_intervals": [
                            {"id": row["id"], "sha256": state.get("sha256"),
                             **{key: state[key] for key in ("source", "source_format") if key in state}}
                            for row in unit["intervals"] if row["symbol"] == symbol
                            for state in (_interval_status(data_dir, row),)]}
            sidecar = target.with_suffix(".meta.json")
            if sidecar.exists():
                previous = read_json(sidecar)
                if previous.get("parquet_sha256") != digest or previous.get("ticks") != df.height:
                    raise ValueError(f"Existing Parquet metadata mismatch: {sidecar}")
            else:
                write_json_atomic(sidecar, row_meta)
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
                   *, retry_missing: bool = False,
                   controller: AdaptiveRequestController | None = None,
                   worker_count: int | None = None, stop_event=None) -> dict:
    require_registered(workstream)
    stop_event = stop_event or StopFileEvent(data_root / ".acquisition-pause.request")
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
    downloaded_intervals = 0
    pause_network = False
    pause_requested = False
    controller = controller or AdaptiveRequestController(worker_cap=worker_count or 1)
    worker_count = max(1, min(int(worker_count or controller.worker_cap), controller.worker_cap))
    available_memory_start = _available_memory_bytes()
    transport = PersistentHTTPTransport(reuse=not controller._paced)
    request_attempts = retry_count = 0
    http_status_counts = Counter()
    latency_samples = []
    completed_since_checkpoint = 0
    events_written = 0
    todo = []
    for row in all_rows:
        current = states[row["id"]]
        if current.get("status") in ("downloaded", "recovered", "valid_empty"):
            continue
        if current.get("status") in UNRESOLVED_SOURCE_STATES and not retry_missing:
            continue
        todo.append(row)

    def obtain(row):
        telemetry = {"attempt_count": 0, "retry_count": 0, "request_latency_ms": [],
                     "http_statuses": [], "retry_delays_seconds": []}
        try:
            result = obtain_interval(row, data_dir, retry_missing=retry_missing,
                                     controller=controller, transport=transport,
                                     telemetry=telemetry, stop_event=stop_event)
            return result, telemetry, None
        except Exception as exc:
            return None, telemetry, exc

    def persist_event(index, row):
        nonlocal completed_since_checkpoint, events_written
        events_written += 1
        with event_path.open("a", encoding="utf-8", newline="") as handle:
            handle.write(json.dumps({"utc": datetime.now(UTC).isoformat(), "id": row["id"],
                                     **states[row["id"]]}, sort_keys=True) + "\n")
            handle.flush()
            if events_written % 20 == 0:
                os.fsync(handle.fileno())
        completed_since_checkpoint += 1
        if completed_since_checkpoint >= 25:
            state.update({"completed_intervals": sum(s.get("status") in
                ("downloaded", "recovered", "valid_empty", *UNRESOLVED_SOURCE_STATES,
                 "invalid_payload", "transient_failed", "restricted")
                for s in states.values()), "downloaded_bytes": downloaded_bytes,
                "downloaded_ticks": downloaded_ticks, "updated_utc": datetime.now(UTC).isoformat(),
                "network_paused": pause_network, "pause_requested": pause_requested,
                "adaptive_transport": controller.snapshot()})
            write_json_atomic(state_path, state)
            completed_since_checkpoint = 0

    acquisition_started = time.monotonic()
    with RunLock(data_dir / "acquisition.lock"):
        with ThreadPoolExecutor(max_workers=worker_count, thread_name_prefix=f"bi5-{workstream}") as pool:
            pending = {}
            next_row = 0
            while pending or (next_row < len(todo) and not pause_network and not pause_requested):
                while (next_row < len(todo) and len(pending) < worker_count
                       and not pause_network and not pause_requested):
                    if stop_event is not None and stop_event.is_set():
                        pause_requested = True
                        break
                    row = todo[next_row]
                    next_row += 1
                    pending[pool.submit(obtain, row)] = row
                if not pending:
                    break
                done, _ = wait(pending, timeout=0.5, return_when=FIRST_COMPLETED)
                for future in done:
                    row = pending.pop(future)
                    result, telemetry, error = future.result()
                    request_attempts += int(telemetry.get("attempt_count", 0))
                    retry_count += int(telemetry.get("retry_count", 0))
                    http_status_counts.update(str(code) for code in telemetry.get("http_statuses", []))
                    latency_samples.extend(telemetry.get("request_latency_ms", []))
                    try:
                        if error is None:
                            data, meta = result
                            status = meta.get("status")
                            states[row["id"]] = {k: meta.get(k) for k in
                                ("status", "ticks", "bytes", "sha256", "http_status", "first_utc", "last_utc",
                                 "classification", "error_type", "error_detail", "content_length", "content_type",
                                 "transport")}
                            if status in ("downloaded", "recovered") and meta.get("origin") != "cache":
                                downloaded_bytes += len(data)
                                downloaded_ticks += int(meta.get("ticks", 0))
                                downloaded_intervals += 1
                        elif isinstance(error, RestrictionError):
                            states[row["id"]] = {"status": "restricted", "error_type": type(error).__name__,
                                                  "detail": str(error)}
                            pause_network = True
                        elif isinstance(error, WorkstreamStopped):
                            states[row["id"]] = {"status": "deferred_after_stop", "ticks": 0, "bytes": 0}
                            pause_requested = True
                        elif isinstance(error, AcquisitionPaused):
                            states[row["id"]] = {"status": "transient_failed", "error_type": type(error).__name__,
                                                  "detail": str(error)}
                            pause_network = True
                        elif isinstance(error, (OSError, ValueError, lzma.LZMAError)):
                            states[row["id"]] = {"status": "invalid_payload", "error_type": type(error).__name__,
                                                  "error_detail": str(error), "classification": "Unresolved acquisition error"}
                        else:
                            raise error
                    finally:
                        if error is not None and telemetry["attempt_count"]:
                            states[row["id"]]["transport"] = telemetry
                        persist_event(events_written + 1, row)
        if stop_event is not None and stop_event.is_set():
            pause_requested = True
        if pause_requested:
            for row in todo[next_row:]:
                states[row["id"]] = {"status": "deferred_after_stop", "ticks": 0, "bytes": 0}
        if completed_since_checkpoint:
            state.update({"completed_intervals": sum(s.get("status") in
                ("downloaded", "recovered", "valid_empty", *UNRESOLVED_SOURCE_STATES,
                 "invalid_payload", "transient_failed", "restricted")
                for s in states.values()), "downloaded_bytes": downloaded_bytes,
                "downloaded_ticks": downloaded_ticks, "updated_utc": datetime.now(UTC).isoformat(),
                "network_paused": pause_network, "pause_requested": pause_requested,
                "adaptive_transport": controller.snapshot()})
            write_json_atomic(state_path, state)
        acquisition_elapsed = max(0.001, time.monotonic() - acquisition_started)
        converted = []
        conversion_started = time.monotonic()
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
        conversion_elapsed = max(0.0, time.monotonic() - conversion_started)
        parquet_bytes_written = sum(int(meta.get("parquet_bytes", 0))
            for unit_result in converted for meta in unit_result.get("symbols", {}).values())
        parquet_ticks_written = sum(int(meta.get("ticks", 0))
            for unit_result in converted for meta in unit_result.get("symbols", {}).values())
        qualification_started = time.monotonic()
        qa = qualify_fx(data_dir) if workstream == "fx-london" else qualify_us100(data_dir)
        qualification_elapsed = max(0.0, time.monotonic() - qualification_started)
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
    latency_sorted = sorted(value for value in latency_samples if isinstance(value, (int, float)))
    provider_retryable_codes = ("408", "425", "429", "500", "502", "503", "504")
    retryable_request_errors = http_status_counts.get("None", 0) + sum(
        http_status_counts.get(code, 0) for code in provider_retryable_codes)
    def request_percentile(p):
        if not latency_sorted:
            return None
        return round(latency_sorted[min(len(latency_sorted) - 1,
                                        int((len(latency_sorted) - 1) * p))], 3)
    report = {"workstream": workstream, "plan": plan_for(workstream)["id"], "attempt": attempt,
              "parent_attempt": state.get("parent_attempt"), "plan_sha256": plan_hash(workstream),
              "code_sha256": ledger.code_hash(), "started_utc": state["started_utc"],
              "finished_utc": datetime.now(UTC).isoformat(), "elapsed_seconds": elapsed,
              "expected_hour_files": len(all_rows), "verified_hour_files": len(all_rows) - len(missing),
              "downloaded_bytes_this_attempt": downloaded_bytes, "downloaded_ticks_this_attempt": downloaded_ticks,
              "downloaded_intervals_this_attempt": downloaded_intervals,
              "verified_throughput_bytes_per_second": downloaded_bytes / acquisition_elapsed,
              "verified_throughput_ticks_per_second": downloaded_ticks / acquisition_elapsed,
              "verified_throughput_intervals_per_second": downloaded_intervals / acquisition_elapsed,
              "acquisition_elapsed_seconds": acquisition_elapsed,
              "parquet_conversion": {"converted_units": len(converted),
                                     "written_bytes": parquet_bytes_written,
                                     "written_ticks": parquet_ticks_written,
                                     "elapsed_seconds": conversion_elapsed},
              "qualification_elapsed_seconds": qualification_elapsed,
              "network_paused": pause_network,
              "source_bytes_verified": sum((s.get("bytes") or 0) for s in states_final.values()
                                            if s.get("status") in ("downloaded", "recovered")),
              "source_ticks_verified": sum((s.get("ticks") or 0) for s in states_final.values()
                                            if s.get("status") in ("downloaded", "recovered")),
              "throughput_bytes_per_second": downloaded_bytes / elapsed,
              "throughput_ticks_per_second": downloaded_ticks / elapsed,
              "request_metrics": {"attempts": request_attempts, "retries": retry_count,
                                  "attempts_per_second": request_attempts / acquisition_elapsed,
                                  "retryable_error_count": retryable_request_errors,
                                  "retryable_error_rate_per_attempt": retryable_request_errors / request_attempts if request_attempts else 0.0,
                                  "retry_rate_per_attempt": retry_count / request_attempts if request_attempts else 0.0,
                                  "http_status_counts": dict(http_status_counts),
                                  "latency_sample_count": len(latency_sorted),
                                  "latency_p50_ms": request_percentile(.50),
                                  "latency_p95_ms": request_percentile(.95),
                                  "adaptive_controller": controller.snapshot(),
                                  "persistent_transport": transport.snapshot(),
                                  "local_hardware_capacity": {"logical_cpu_count": os.cpu_count(),
                                                               "available_memory_bytes_at_start": available_memory_start,
                                                               "worker_count": worker_count}},
              "event_log_sha256": event_log_sha256,
              "storage_estimate": estimate, "missing_intervals": [
                  {"id": row["id"], **{key: states_final[row["id"]].get(key) for key in (
                      "status", "detail", "error_detail", "error_type", "http_status")}}
                  for row in missing], "qa": _compact_qa_summary(qa),
              "intervals": [{"id": row["id"], **states_final[row["id"]]} for row in all_rows],
              "pause_requested": pause_requested,
              "status": ("paused" if pause_requested else
                         "completed" if not missing and qa["status"] == "qualified" else "inconclusive")}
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
        if "non-retryable HTTP" in detail:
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
                               *, retry_missing: bool = False,
                               controller: AdaptiveRequestController | None = None,
                               worker_count: int | None = None, stop_event=None,
                               max_resumes: int = AUTO_RESUME_ROUNDS,
                               backoff_base_seconds: int = AUTO_RESUME_BACKOFF_BASE_SECONDS,
                               backoff_max_seconds: int = AUTO_RESUME_BACKOFF_MAX_SECONDS,
                               runner=None, sleeper=None) -> dict:
    """Resume bounded transient failures automatically; stop on restrictions and unresolved data."""
    if max_resumes < 0 or backoff_base_seconds < 0 or backoff_max_seconds < 0:
        raise ValueError("resume and backoff limits must be nonnegative")
    runner = runner or run_workstream
    test_sleeper = sleeper
    stop_event = stop_event or StopFileEvent(data_root / ".acquisition-pause.request")
    current_action = action
    resumes_used = 0
    history = []
    report = {}
    while True:
        report = runner(workstream, data_root, current_action,
                        retry_missing=retry_missing, controller=controller,
                        worker_count=worker_count, stop_event=stop_event)
        history.append({key: report.get(key) for key in (
            "attempt", "parent_attempt", "status", "verified_hour_files",
            "expected_hour_files", "downloaded_bytes_this_attempt",
            "downloaded_ticks_this_attempt", "manifest_sha256", "network_paused")})
        if stop_event.is_set() or report.get("pause_requested"):
            stop_reason = "pause_requested"
            break
        if controller and controller.restricted:
            stop_reason = "provider_or_endpoint_restriction"
            break
        retry_after = _transient_retry_after(report) if report.get("network_paused") else None
        if retry_after is None:
            stop_reason = "completed" if report.get("status") == "completed" else "no_retryable_network_failure"
            break
        if resumes_used >= max_resumes:
            stop_reason = "automatic_resume_limit_reached"
            break
        backoff = min(backoff_base_seconds * (2 ** resumes_used), backoff_max_seconds)
        # The shared controller already retains the absolute provider deadline.
        delay = backoff if controller else max(backoff, retry_after)
        if test_sleeper:
            test_sleeper(delay)
        else:
            until = time.monotonic() + delay
            while time.monotonic() < until and not stop_event.is_set():
                time.sleep(min(0.5, max(0, until - time.monotonic())))
            if stop_event.is_set():
                stop_reason = "pause_requested"
                break
        resumes_used += 1
        current_action = "resume"
    report["automatic_recovery"] = {"status": stop_reason,
                                    "resume_rounds_used": resumes_used,
                                    "max_resume_rounds": max_resumes,
                                    "attempts": history}
    return report


@contextmanager
def acquisition_heartbeat(data_root, controller, keys, mode):
    path = data_root / "acquisition-live.json"
    done = threading.Event()

    def publish(running):
        snapshot = controller.snapshot()
        write_json_atomic(path, {
            "heartbeat_utc": datetime.now(UTC).isoformat(), "pid": os.getpid(),
            "running": running, "workstreams": keys, "mode": mode, **snapshot})

    def monitor():
        while not done.wait(HEARTBEAT_SECONDS):
            try:
                publish(True)
            except OSError as exc:
                print(f"Acquisition heartbeat write failed: {exc}", flush=True)

    publish(True)
    thread = threading.Thread(target=monitor, name="acquisition-heartbeat", daemon=True)
    thread.start()
    try:
        yield
    finally:
        done.set()
        thread.join()
        publish(False)


def inspect_status(workstream: str, data_root: Path) -> dict:
    data_dir = data_root / workstream
    state_path = _run_state(data_dir)
    state = read_json(state_path) if state_path.is_file() else {"status": "not_started"}
    rows = intervals_for(workstream)
    source = [_interval_status(data_dir, row) for row in rows]
    counts = Counter(item.get("status", "pending") for item in source)
    live_path = data_root / "acquisition-live.json"
    live = read_json(live_path) if live_path.is_file() else None
    if live:
        live["heartbeat_age_s"] = (datetime.now(UTC) - datetime.fromisoformat(live["heartbeat_utc"])).total_seconds()
        live["heartbeat_stale"] = live["running"] and live["heartbeat_age_s"] > 3 * HEARTBEAT_SECONDS
    return {"workstream": workstream, "state": state,
            "pause_requested": (data_root / ".acquisition-pause.request").is_file(),
            "expected_hour_files": len(rows),
            "interval_status_counts": dict(counts), "verified_bytes": sum(item.get("bytes") or 0 for item in source),
            "live_acquisition": live if live and workstream in live["workstreams"] else None}


def run_all_selected(args, keys):
    for key in keys:
        require_registered(key)
    with RunLock(args.data_root / "acquisition-process.lock"):
        # A previous collector may predate the shared process lock.
        for key in PLAN_FILES:
            lock_path = args.data_root / key / "acquisition.lock"
            if lock_path.is_file() and _process_alive(int(read_json(lock_path)["pid"])):
                raise RuntimeError(f"{key} acquisition already running")
        (args.data_root / ".acquisition-pause.request").unlink(missing_ok=True)
        paced = args.mode == "paced"
        worker_cap = min(2, len(keys)) if paced else acquisition_worker_capacity()
        controller = AdaptiveRequestController(worker_cap=worker_cap, paced=paced,
            cooldown_path=args.data_root / "provider-cooldown.json")
        worker_counts = [worker_cap] if len(keys) == 1 else [
            max(1, worker_cap // 2), max(1, worker_cap - worker_cap // 2)]
        with acquisition_heartbeat(args.data_root, controller, keys, args.mode):
            with ThreadPoolExecutor(max_workers=len(keys)) as pool:
                futures = {key: pool.submit(run_recoverable_workstream, key, args.data_root,
                    args.action, retry_missing=args.retry_missing, controller=controller, worker_count=count)
                    for key, count in zip(keys, worker_counts)}
                return {key: future.result() for key, future in futures.items()}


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
    parser.add_argument("action", choices=("register", "preflight", "estimate", "start", "resume", "pause", "status", "qualify"))
    parser.add_argument("--data-root", type=Path, default=ROOT / "local" / "historical-acquisition")
    parser.add_argument("--jforex-reference", type=Path)
    parser.add_argument("--confirm-authorized", action="store_true")
    parser.add_argument("--retry-missing", action="store_true")
    parser.add_argument("--mode", choices=("paced", "adaptive"), default="paced")
    args = parser.parse_args(argv)
    keys = list(PLAN_FILES) if args.workstream == "all" else [args.workstream]
    if args.action == "pause":
        path = request_acquisition_pause(args.data_root)
        print(_format_result({"status": "pause_requested", "checkpoint_file": str(path)}))
        return
    if args.action == "register":
        for key in keys:
            ledger.register(plan_for(key))
        print("Registered: " + ", ".join(plan_for(k)["id"] for k in keys))
        return
    if args.action in ("preflight", "start", "resume") and not args.confirm_authorized:
        parser.error("Use the operator-confirmed historical-data authorization for network access")
    if args.action == "preflight":
        with RunLock(args.data_root / "acquisition-process.lock"):
            controller = AdaptiveRequestController(worker_cap=1, paced=True,
                cooldown_path=args.data_root / "provider-cooldown.json")
            result = {key: preflight(key, args.data_root, args.jforex_reference, controller=controller)
                      for key in keys}
    elif args.action == "start" or args.action == "resume":
        result = run_all_selected(args, keys)
    elif args.action == "estimate":
        result = {k: estimate_storage(k, args.data_root) for k in keys}
    elif args.action == "status":
        result = {k: inspect_status(k, args.data_root) for k in keys}
    elif args.action == "qualify":
        result = {k: (qualify_fx(args.data_root / k) if k == "fx-london"
                      else qualify_us100(args.data_root / k)) for k in keys}
    if args.action == "preflight":
        result = {k: _preflight_summary(v) for k, v in result.items()}
    print(_format_result(result))
    if any(v.get("status") in ("blocked", "inconclusive") for v in result.values()):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
