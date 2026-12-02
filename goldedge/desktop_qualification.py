"""Verify and import frozen discovery exports from the desktop JForex collector."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack, closing
from datetime import datetime, timedelta, UTC
import lzma
from pathlib import Path
import sqlite3

import numpy as np
import polars as pl

from . import historical_acquisition as a
from . import jforex_historical as j
from . import ledger

RECORDS = np.dtype([("ms", ">u4"), ("ask", ">u4"), ("bid", ">u4"),
                    ("av", ">f4"), ("bv", ">f4")])


def checked_records(data, row):
    if not data or len(data) > a.MAX_DECOMPRESSED_BYTES or len(data) % RECORDS.itemsize:
        raise ValueError("Invalid binary size")
    values = np.frombuffer(data, dtype=RECORDS)
    ms, bid, ask = (values[k] for k in ("ms", "bid", "ask"))
    lower, upper = a.PRICE_BOUNDS[row["symbol"]]
    divisor = a.MARKETS[row["symbol"]]["price_divisor"]
    if (ms[-1] >= 3600000 or np.any(ms[1:] < ms[:-1]) or np.any(bid > ask)
            or np.any(bid < lower * divisor) or np.any(ask > upper * divisor)):
        raise ValueError("Timestamp, quote order or scale invalid")
    for volume in (values["av"], values["bv"]):
        if not np.isfinite(volume).all() or np.any(volume < 0):
            raise ValueError("Invalid quote volume")
    return values


def validate_proof(root):
    stage = root / "desktop-fast"
    expected = {}
    for key in a.PLAN_FILES:
        for record in a.preflight_samples(key):
            if record["date"] == "2015-02-10" and record["hour_utc"] == 8:
                bi5, _ = a.load_cached(root / key, record)
                expected[record["symbol"]] = a.sha256(lzma.decompress(bi5))
    if set(expected) != {"EURUSD", "GBPUSD", "USDJPY", "US100"}:
        raise ValueError("Independent proof incomplete")
    logs = sorted(stage.glob("run-*.tsv"))
    if not logs:
        raise ValueError("No desktop run provenance")
    for log in logs:
        found = {}
        for line in log.read_text(encoding="utf-8").splitlines():
            parts = line.split("\t")
            if len(parts) == 4 and parts[1] == "sample_exact":
                found[parts[2]] = parts[3]
        if found != expected:
            raise ValueError(f"Desktop run sample differs: {log.name}")
    return expected


def pick_records(data_dir, row):
    native = a.load_jforex_source(data_dir, row)
    bi5 = a.load_cached(data_dir, row)
    raw = lzma.decompress(bi5[0]) if bi5 and bi5[0] else None
    if raw and native and raw != native[0]:
        raise ValueError("Existing native and BI5 sources differ")
    return raw or (native[0] if native else None), "bi5" if raw else (
        native[1]["source"] if native else None)


def import_stream(key, root, proof, checkpoint):
    base = root / key
    stage = root / "desktop-fast" / "exports"
    stats = defaultdict(Counter)
    unresolved, failures, available = [], [], set()
    stage_seen = set()
    for i, row in enumerate(a.intervals_for(key), 1):
        symbol, day, hour = (row[k] for k in ("symbol", "date", "hour_utc"))
        annual = stats[f"{symbol}/{day[:4]}"]
        annual["scheduled"] += 1
        path = stage / symbol / day / f"{hour:02}.ticks"
        side = path.with_suffix(".sha256")
        stage_seen.add(path)
        try:
            existing, origin = pick_records(base, row)
            if path.exists() or side.exists():
                annual["staged"] += 1
                raw = path.read_bytes()
                if a.sha256(raw) != side.read_text(encoding="ascii").strip():
                    raise ValueError("Desktop export SHA-256 mismatch")
                values = checked_records(raw, row)
                annual["staged_ticks"] += len(values)
                if existing:
                    if existing != raw:
                        raise ValueError("Desktop export differs from verified source")
                    annual["existing_exact"] += 1
                else:
                    start = datetime.fromisoformat(day).replace(hour=hour, tzinfo=UTC)
                    endpoints = [(start + timedelta(milliseconds=int(values["ms"][n])),)
                                 for n in (0, -1)]
                    # The persist helper records count and edges. Keep the validated
                    # record view in memory rather than constructing Python tick tuples.
                    ticks = TickEdges(len(values), endpoints)
                    j.persist_native_hour(base, row, raw, ticks, stage,
                        source="jforex_desktop_export", evidence={
                            "desktop_export_path": path.relative_to(root).as_posix(),
                            "desktop_proof_sha256": proof[symbol]})
                    existing, origin = raw, "jforex_desktop_export"
            if existing:
                values = checked_records(existing, row)
                annual["verified"] += 1
                annual["ticks"] += len(values)
                annual[origin] += 1
                spread = values["ask"] - values["bid"]
                annual["zero_spread"] += int(np.count_nonzero(spread == 0))
                annual["max_scaled_spread"] = max(annual["max_scaled_spread"], int(spread.max()))
                # Records at equal timestamps remain in provider order, including exact repeats.
                same_ms = values["ms"][1:] == values["ms"][:-1]
                if same_ms.any():
                    candidates = np.flatnonzero(same_ms)
                    tied = np.unique(np.concatenate((candidates, candidates + 1)))
                    annual["duplicates"] += len(tied) - len(np.unique(values[tied]))
                available.add(row["id"])
            else:
                marker = ("synchronous_empty" if path.with_suffix(".sync-empty").exists()
                          else "unverified_empty" if path.with_suffix(".empty").exists()
                          else "no_desktop_marker")
                annual[marker] += 1
                unresolved.append({"symbol": symbol, "date": day, "hour_utc": hour, "evidence": marker})
        except (OSError, ValueError) as exc:
            annual["integrity_errors"] += 1
            failures.append({"interval": row["id"], "reason": str(exc)})
        if i % 2000 == 0:
            print(key, "audited", i, flush=True)
    extra = {}
    for symbol in a.SYMBOLS[key]:
        for suffix in (".ticks", ".sha256", ".empty", ".sync-empty"):
            extra[f"{symbol}/{suffix}"] = sum(
                p.with_suffix(".ticks") not in stage_seen
                for p in (stage / symbol).glob(f"*/*{suffix}"))
    result = {"annual_source": stats, "unresolved": unresolved, "integrity_errors": failures,
              "off_schedule_artifacts": extra}
    a.write_json_atomic(checkpoint, result)
    return result, available


class TickEdges:
    def __init__(self, count, edges):
        self.count, self.edges = count, edges

    def __len__(self):
        return self.count

    def __getitem__(self, index):
        return self.edges[index]


def convert(key, root, available):
    base = root / key
    converted, incomplete, errors = 0, 0, []
    for i, unit in enumerate(a.units_for(key), 1):
        if not set(unit["interval_ids"]) <= available:
            incomplete += 1
            continue
        chunks = defaultdict(list)
        start, end = [int(datetime.fromisoformat(unit[k]).timestamp() * 1000)
                      for k in ("start_utc", "end_utc")]
        try:
            for row in unit["intervals"]:
                data, _ = pick_records(base, row)
                values = checked_records(data, row)
                utc = datetime.fromisoformat(row["date"]).replace(hour=row["hour_utc"], tzinfo=UTC)
                ms = values["ms"].astype("int64") + int(utc.timestamp() * 1000)
                mask = (start <= ms) & (ms < end)
                divisor = a.MARKETS[row["symbol"]]["price_divisor"]
                chunks[row["symbol"]].append(pl.DataFrame({
                    "timestamp_utc": pl.Series(ms[mask]).cast(pl.Datetime("ms", "UTC")),
                    "bid": values["bid"][mask] / divisor, "ask": values["ask"][mask] / divisor,
                    "bid_volume": values["bv"][mask].astype("float64"),
                    "ask_volume": values["av"][mask].astype("float64")}))
            frames = {symbol: pl.concat(parts) for symbol, parts in chunks.items()}
            a._write_parquet_unit(key, unit, base, frames=frames)
            converted += 1
        except (OSError, ValueError, pl.exceptions.PolarsError) as exc:
            errors.append({"unit": unit["id"], "reason": str(exc)})
        if i % 200 == 0:
            print(key, "Parquet units audited", i, "converted or verified", converted, flush=True)
    return {"verified_units": converted, "missing_source_units": incomplete, "errors": errors}


def main():
    import msvcrt

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    out = root / "qa" / ("desktop-qualification-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ"))
    with ExitStack() as locks:
        handle = locks.enter_context((root / "desktop-bulk" / "desktop.lock").open("r+b"))
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        locks.enter_context(a.RunLock(root / "acquisition-process.lock"))
        for key in a.PLAN_FILES:
            locks.enter_context(a.RunLock(root / key / "acquisition.lock"))
            a.require_registered(key)
        proof = validate_proof(root)
        out.mkdir(parents=True)
        with closing(sqlite3.connect(ledger.DB)) as source, closing(sqlite3.connect(out / "registry-before.sqlite3")) as target:
            if source.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ValueError("Registry integrity check failed")
            source.backup(target)
        print("Evidence directory", out, flush=True)
        runs = {}
        for key in a.PLAN_FILES:
            attempt = ledger.start(a.plan_for(key)["id"], {"operation": "desktop_qualification",
                                   "plan_sha256": a.plan_hash(key)})
            checkpoint = out / (key + "-inventory.json")
            result, available = import_stream(key, root, proof, checkpoint)
            runs[key] = (attempt, result, available)
        for key, (attempt, result, available) in runs.items():
            result["parquet"] = convert(key, root, available)
            report = (a.qualify_fx if key == "fx-london" else a.qualify_us100)(
                root / key, write_report=False)
            path = out / (key + "-qualification.json")
            a.write_json_atomic(path, report)
            summary = {k: v for k, v in result.items() if k != "unresolved"}
            summary.update(qualification_sha256=a.file_sha256(path), qualification_status=report["status"],
                           unresolved_hours=len(result["unresolved"]), annual_qualification=report["annual"])
            a.write_json_atomic(out / (key + "-summary.json"), summary)
            passes = report["status"] == "qualified" and not (
                result["integrity_errors"] or result["parquet"]["errors"])
            ledger.finish(attempt, "completed" if passes else "inconclusive",
                          {"status": "qualified" if passes else "inconclusive", "attempt": attempt,
                           "summary_sha256": a.file_sha256(out / (key + "-summary.json")),
                           "qualification_sha256": summary["qualification_sha256"]})
            print(key, "finished", summary["qualification_status"], flush=True)


if __name__ == "__main__":
    main()
