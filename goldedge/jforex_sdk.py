"""Resume frozen historical acquisition through a single standalone JForex session."""
from __future__ import annotations

import argparse
from collections import Counter, deque
from datetime import UTC, datetime, timedelta
import getpass
from itertools import groupby, zip_longest
import json
import os
from pathlib import Path
from queue import Empty, Queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time

from . import historical_acquisition as acquisition
from . import jforex_historical as native
from . import ledger

SDK_SOURCE = "jforex_standalone_sdk"
VERSION = "3.6.51"
LIVE = "jforex-sdk-live.json"
PAUSE = ".jforex-sdk-pause.request"


class SDKFailure(RuntimeError):
    pass


class SDKRestriction(SDKFailure):
    pass


class SDKPause(SDKFailure):
    pass


def start_stamp(row):
    return datetime.fromisoformat(row["date"]).replace(tzinfo=UTC) + timedelta(hours=row["hour_utc"])


def pending_batches(rows, data_dir, limit):
    """Split the frozen schedule at verified/historical unresolved hours and session gaps."""
    for _, group in groupby(rows, key=lambda row: (row["feed"], row["date"])):
        batch = []
        for row in group:
            if any(path.exists() for path in acquisition.raw_paths(data_dir, row)):
                continue
            if acquisition.jforex_source_paths(data_dir, row)[1].exists():
                continue
            if batch and (len(batch) == limit or row["hour_utc"] != batch[-1]["hour_utc"] + 1):
                yield batch
                batch = []
            batch.append(row)
        if batch:
            yield batch


def prepare_classpath(runtime: Path) -> str:
    target = runtime / "classpath.txt"
    if not target.is_file():
        pom = acquisition.ROOT / "jforex" / "sdk" / "pom.xml"
        # Maven on Windows is a .cmd shim. Arguments here contain no credentials.
        maven = shutil.which("mvn")
        if maven is None:
            raise SDKFailure("Maven was not found on PATH")
        process = subprocess.run([maven, "-o", "-B", "-f", str(pom),
            "org.apache.maven.plugins:maven-dependency-plugin:3.8.1:build-classpath",
            f"-Dmdep.outputFile={target}"], cwd=runtime, capture_output=True, timeout=90)
        if process.returncode:
            raise SDKFailure("Offline Maven SDK classpath resolution failed")
    return target.read_text(encoding="utf-8").strip()


class Session:
    def __init__(self, runtime, cache, credentials, heartbeat):
        source = acquisition.ROOT / "jforex" / "sdk" / "HistoricalProbe.java"
        home = runtime / "home"
        home.mkdir(exist_ok=True)
        self.heartbeat = heartbeat
        self.process = subprocess.Popen(
            ["java", "-Djava.awt.headless=true", "-Dlog4j.defaultInitOverride=true",
             f"-Duser.home={home}", "-Dsun.net.client.defaultConnectTimeout=10000",
             "-Dsun.net.client.defaultReadTimeout=15000",
             "--class-path", prepare_classpath(runtime), str(source), str(cache), "--pipe"],
            cwd=runtime, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, encoding="utf-8", errors="replace", bufsize=1)
        self.events = Queue()
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()
        try:
            self._send("\n".join(credentials))
            self._until("CONNECTED ", 60)
        except BaseException:
            self.close()
            raise

    def _read(self):
        for line in self.process.stdout:
            self.events.put(line.strip())
        self.events.put(None)

    def _send(self, text):
        self.process.stdin.write(text + "\n")
        self.process.stdin.flush()

    def _until(self, pattern, seconds):
        deadline = time.monotonic() + seconds
        self.complete = False
        while time.monotonic() < deadline:
            self.heartbeat()
            try:
                line = self.events.get(timeout=0.5)
            except Empty:
                continue
            if line is None or line.startswith("FAILED "):
                raise SDKFailure("SDK exited or failed before completing the operation")
            if line == "SDK_WARNING category=possible_http_429":
                raise SDKRestriction("SDK reported possible HTTP 429. Historical acquisition stopped")
            if line.startswith("HISTORY_FINISHED "):
                self.complete = line.endswith("complete=true")
            if line.startswith(pattern):
                return line
        raise SDKFailure("SDK operation exceeded its deadline")

    def download(self, batch):
        start = start_stamp(batch[0]).isoformat().replace("+00:00", "Z")
        self._send(f"{batch[0]['feed']} {start} {len(batch)}")
        response = self._until("HISTORY_RETURNED ", 195)
        if not self.complete:
            raise SDKFailure("SDK future returned without a complete history result")
        return int(response.rsplit("elapsed_ms=", 1)[1]) / 1000.0

    def close(self):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.reader.join(timeout=2)
        self.process.stdout.close()


def run(data_root: Path, cache: Path, credentials, fx_hours=4, us_hours=12, max_batches=None):
    live_path = data_root / LIVE
    with acquisition.RunLock(data_root / "acquisition-process.lock"):
        for key in acquisition.PLAN_FILES:
            acquisition.require_registered(key)
            lock = data_root / key / "acquisition.lock"
            if lock.is_file() and acquisition._process_alive(int(acquisition.read_json(lock)["pid"])):
                raise RuntimeError(f"{key} acquisition already running")
        (data_root / PAUSE).unlink(missing_ok=True)
        proof = native.check_samples(data_root, cache, None, {2015})
        if len(proof) != 4 or any(row["status"] != "matched" for row in proof):
            raise SDKFailure("All four exact 2015 SDK versus BI5 samples must exist in the SDK cache")

        with tempfile.TemporaryDirectory(prefix="goldedge-jforex-runtime-") as folder:
            return _collect(data_root, cache, credentials, Path(folder), proof,
                            fx_hours, us_hours, max_batches, live_path)


def _collect(root, cache, credentials, runtime, proof, fx_hours, us_hours, max_batches, live_path):
    keys = ("fx-london", "us100")
    rows = {k: acquisition.intervals_for(k) for k in keys}
    batches = {k: list(pending_batches(rows[k], root / k, n))
               for k, n in zip(keys, (fx_hours, us_hours))}
    remaining = {k: sum(map(len, batches[k])) for k in keys}
    units = {k: acquisition.units_for(k) for k in keys}
    by_id = {}
    for k in keys:
        for unit in units[k]:
            for ident in unit["interval_ids"]:
                by_id.setdefault(ident, []).append(unit)
    stats = {k: Counter() for k in keys}
    attempts = {}
    entered = time.monotonic()
    active = None
    interval_rate = deque()
    last_progress = entered
    last_publish = 0.0
    phase = "starting"
    failure = None
    running = True
    session = None
    total_batches = 0

    def heartbeat(force=False):
        nonlocal last_publish
        now = time.monotonic()
        if running and (root / PAUSE).is_file():
            raise SDKPause("operator_pause")
        if not force and now - last_publish < 2:
            return
        last_publish = now
        while interval_rate and now - interval_rate[0][0] > 60:
            interval_rate.popleft()
        window = max(1.0, min(60.0, now - entered))
        rates = [sum(x[i] for x in interval_rate) / window for i in range(1, 4)]
        acquisition.write_json_atomic(live_path, {
            "running": running, "heartbeat_utc": datetime.now(UTC).isoformat(), "pid": os.getpid(),
            "phase": phase, "error": failure, "concurrency": int(active is not None),
            "active_request": ({"workstream": active[0], "instrument": active[1],
                "first_interval": active[2], "hours": active[3], "elapsed_s": now - active[4]} if active else None),
            "verified_intervals_per_second": rates[0], "verified_ticks_per_second": rates[1],
            "verified_bytes_per_second": rates[2], "elapsed_seconds": now - entered,
            "remaining_pending_hours": remaining,
            "estimated_remaining_seconds": sum(remaining.values()) / rates[0] if rates[0] else None,
            "seconds_since_last_success": now - last_progress if any(stats[k]["verified_intervals"]
                for k in keys) else None,
            "stall_detected": running and now - last_progress > 120,
            "workstreams": {k: dict(stats[k]) for k in keys}})

    def begin(k):
        attempt = ledger.start(acquisition.plan_for(k)["id"], {"source": SDK_SOURCE,
            "sdk_version": VERSION, "plan_sha256": acquisition.plan_hash(k),
            "sample_native_sha256": {e["interval"]: e["native_sha256"] for e in proof}})
        directory = root / k / "runs" / attempt
        directory.mkdir(parents=True)
        attempts[k] = (attempt, directory)
        return directory

    try:
        heartbeat(force=True)
        for pair in zip_longest(*(batches[k] for k in keys)):
            for k, batch in zip(keys, pair):
                if not batch:
                    continue
                if max_batches is not None and total_batches >= max_batches:
                    raise SDKPause("benchmark_window_complete")
                heartbeat()
                run_dir = attempts[k][1] if k in attempts else begin(k)
                seen_before = {row["id"] for row in batch if native.cache_path(cache, row).is_file()
                    and native.cache_path(cache, row).stat().st_size > 0}
                for retry in range(3):
                    try:
                        if session is None:
                            phase = "connecting"
                            heartbeat(force=True)
                            session = Session(runtime, cache, credentials, heartbeat)
                        phase = "retrieving"
                        active = (k, batch[0]["symbol"], batch[0]["id"], len(batch), time.monotonic())
                        stats[k]["sdk_requests"] += 1
                        heartbeat(force=True)
                        remote_seconds = session.download(batch)
                        active = None
                        break
                    except (SDKRestriction, SDKPause):
                        raise
                    except (SDKFailure, OSError):
                        stats[k]["errors"] += 1
                        if session is not None:
                            session.close()
                            session = None
                        active = None
                        if retry == 2:
                            raise
                        stats[k]["retries"] += 1
                        phase = "reconnect_backoff"
                        until = time.monotonic() + 10 * (2 ** retry)
                        while time.monotonic() < until:
                            heartbeat()
                            time.sleep(0.5)
                phase = "validating_and_writing"
                validation_started = time.monotonic()
                current = []
                with (run_dir / "sdk-events.jsonl").open("a", encoding="utf-8") as event_log:
                    for row in batch:
                        path = native.cache_path(cache, row)
                        if not path.is_file() or not path.stat().st_size:
                            record = {"interval": row["id"], "status": "sdk_empty_response_unverified"}
                            stats[k]["unresolved"] += 1
                        else:
                            data = native.read_native(path)
                            ticks = acquisition.decode_tick_records(data, row["symbol"],
                                                                   row["date"], row["hour_utc"])
                            record = native.persist_native_hour(root / k, row, data, ticks, cache,
                                source=SDK_SOURCE, evidence={"sdk_version": VERSION,
                                    "attempt": attempts[k][0], "sdk_batch_first": batch[0]["id"],
                                    "sdk_batch_hours": len(batch), "sdk_fetch_seconds": remote_seconds,
                                    "sdk_cache_hit": row["id"] in seen_before})
                            stats[k]["verified_intervals"] += 1
                            stats[k]["cache_hits"] += row["id"] in seen_before
                            stats[k]["cold_verified_intervals"] += row["id"] not in seen_before
                            stats[k]["verified_ticks"] += len(ticks)
                            stats[k]["verified_bytes"] += len(data)
                            remaining[k] -= 1
                            last_progress = time.monotonic()
                            interval_rate.append((last_progress, 1, len(ticks), len(data)))
                            current.extend(by_id[row["id"]])
                        event_log.write(json.dumps(record, sort_keys=True) + "\n")
                    event_log.flush()
                    os.fsync(event_log.fileno())
                stats[k]["sdk_fetch_seconds"] += remote_seconds
                stats[k]["validation_write_seconds"] += time.monotonic() - validation_started
                converted = set()
                conversion_started = time.monotonic()
                for unit in current:
                    if unit["id"] in converted:
                        continue
                    converted.add(unit["id"])
                    states = {row["id"]: acquisition._interval_status(root / k, row) for row in unit["intervals"]}
                    if acquisition._unit_ready(unit, states):
                        acquisition._write_parquet_unit(k, unit, root / k)
                        stats[k]["converted_units"] += 1
                stats[k]["conversion_seconds"] += time.monotonic() - conversion_started
                total_batches += 1
                heartbeat(force=True)
                if time.monotonic() - last_progress > 120:
                    raise SDKFailure("No verified history across the recent completed SDK batches")
        phase = "collection_finished" if not sum(remaining.values()) else "unresolved"
        for k, fn in zip(keys, (acquisition.qualify_fx, acquisition.qualify_us100)):
            if remaining[k] == 0:
                report = fn(root / k, write_report=False)
                directory = attempts[k][1] if k in attempts else begin(k)
                acquisition.write_json_atomic(directory / "qualification.json", report)
                stats[k]["qualification_status"] = report["status"]
    except SDKPause as error:
        phase = "paused"
        failure = str(error)
    except (SDKFailure, OSError, ValueError) as error:
        phase = "blocked" if isinstance(error, SDKRestriction) else "failed"
        failure = str(error)
    finally:
        running = False
        active = None
        if session is not None:
            session.close()
        for k, (attempt, directory) in attempts.items():
            events = directory / "sdk-events.jsonl"
            manifest = directory / "manifest.json"
            report = {"source": SDK_SOURCE, "workstream": k, "sdk_version": VERSION,
                      "status": phase, "failure": failure, "remaining_pending_hours": remaining[k],
                      "event_log_sha256": acquisition.file_sha256(events) if events.is_file() else None,
                      **dict(stats[k])}
            acquisition.write_json_atomic(manifest, report)
            ledger.finish(attempt, "completed" if phase == "collection_finished" else "inconclusive",
                report | {"manifest_sha256": acquisition.file_sha256(manifest)})
        heartbeat(force=True)
    return 2 if phase in ("blocked", "failed") else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "background", "pause", "status"))
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--fx-hours", type=int, default=4, choices=range(1, 5))
    parser.add_argument("--us-hours", type=int, default=12, choices=range(1, 25))
    parser.add_argument("--max-batches", type=int)
    parser.add_argument("--private-pipe", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.action == "status":
        print((args.data_root / LIVE).read_text(encoding="utf-8"))
        return 0
    if args.action == "pause":
        acquisition.write_json_atomic(args.data_root / PAUSE, {"requested_utc": datetime.now(UTC).isoformat()})
        return 0
    if args.cache is None or not args.cache.is_dir():
        parser.error("Provide the dedicated SDK cache that contains the verified sample hours")
    if args.private_pipe:
        credentials = (sys.stdin.readline().rstrip("\r\n"), sys.stdin.readline().rstrip("\r\n"))
    else:
        credentials = (getpass.getpass("JForex demo login (hidden): "), getpass.getpass("JForex demo password (hidden): "))
    if not all(credentials):
        parser.error("Provide a demo login and password")
    if args.action == "background":
        command = [sys.executable, "-m", "goldedge.jforex_sdk", "run",
            "--data-root", str(args.data_root), "--cache", str(args.cache), "--fx-hours", str(args.fx_hours),
            "--us-hours", str(args.us_hours), "--private-pipe"]
        if args.max_batches is not None:
            command.extend(["--max-batches", str(args.max_batches)])
        with (args.data_root / "jforex-sdk-supervisor.log").open("a", encoding="utf-8") as log:
            process = subprocess.Popen(command, cwd=acquisition.ROOT, stdin=subprocess.PIPE,
                stdout=log, stderr=log, encoding="utf-8", creationflags=subprocess.DETACHED_PROCESS)
            process.stdin.write("\n".join(credentials) + "\n")
            process.stdin.close()
        print(f"JForex SDK supervisor pid {process.pid}")
        return 0
    return run(args.data_root, args.cache, credentials, args.fx_hours, args.us_hours, args.max_batches)


if __name__ == "__main__":
    raise SystemExit(main())
