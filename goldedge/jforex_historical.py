"""Reconcile native JForex historical caches without rewriting BI5 evidence."""
from __future__ import annotations

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
import json
import lzma
import os
from pathlib import Path
import time
from uuid import uuid4

from . import historical_acquisition as acquisition
from . import ledger


def cache_path(root: Path, row: dict) -> Path:
    year, month, day = row["date"].split("-")
    return root / row["feed"] / year / f"{int(month) - 1:02}" / day / f"{row['hour_utc']:02}h_ticks.bi5"


def read_native(path: Path) -> bytes:
    with path.open("rb") as handle:
        data = handle.read(acquisition.MAX_DECOMPRESSED_BYTES + 1)
    if not data or len(data) > acquisition.MAX_DECOMPRESSED_BYTES:
        raise ValueError(f"Empty or oversized JForex cache file: {path.name}")
    return data


def compare_desktop(data: bytes, row: dict, reference: Path) -> tuple[list[tuple], dict]:
    ticks = acquisition.decode_tick_records(data, row["symbol"], row["date"], row["hour_utc"])
    result = acquisition.compare_jforex(ticks, reference, acquisition.MARKETS[row["symbol"]]["price_divisor"])
    with reference.open(encoding="utf-8-sig", newline="") as handle:
        stamps = [datetime.fromisoformat(r["timestamp_utc"].replace("Z", "+00:00"))
                  for r in csv.DictReader(handle)]
    result["same_quote_order"] = [t[0] for t in ticks] == stamps
    result["equivalent"] = result["equivalent"] and result["same_quote_order"] and bool(ticks)
    return ticks, result


def check_samples(data_root: Path, cache: Path, references: Path | None, years) -> list[dict]:
    results = []
    for key in acquisition.PLAN_FILES:
        for row in acquisition.preflight_samples(key):
            if int(row["date"][:4]) not in years:
                continue
            result = {"interval": row["id"], "status": "sdk_sample_missing"}
            native = cache_path(cache, row)
            if native.is_file() and native.stat().st_size:
                data = read_native(native)
                existing = acquisition.load_cached(data_root / key, row)
                ticks = acquisition.decode_tick_records(data, row["symbol"], row["date"], row["hour_utc"])
                exact = bool(existing and existing[0] and data == lzma.decompress(existing[0]))
                result.update(ticks=len(ticks), bytes=len(data), native_sha256=acquisition.sha256(data),
                              exact_decompressed_bi5_match=exact, status="matched" if exact else "mismatch")
                if references:
                    reference = references / row["symbol"] / row["date"] / f"{row['hour_utc']:02}.csv"
                    if reference.is_file():
                        _, result["jforex_csv_comparison"] = compare_desktop(data, row, reference)
                        if not result["jforex_csv_comparison"]["equivalent"]:
                            result["status"] = "mismatch"
            results.append(result)
    return results


def persist_native_hour(data_dir: Path, row: dict, data: bytes, ticks, cache_root: Path,
                        *, source: str, evidence: dict) -> dict:
    # Preserve published BI5 data and metadata. Verified exports can fill an unresolved hour.
    raw, raw_meta = acquisition.raw_paths(data_dir, row)
    if raw.exists() or (raw_meta.exists() and (source != "jforex_desktop_export"
            or acquisition.read_json(raw_meta).get("status") not in acquisition.UNRESOLVED_SOURCE_STATES)):
        raise ValueError("An existing BI5 interval must be preserved")
    if not ticks:
        raise ValueError(f"No native tick records for {row['id']}")
    payload, sidecar = acquisition.jforex_source_paths(data_dir, row)
    if sidecar.exists():
        raise FileExistsError(sidecar)
    digest = acquisition.sha256(data)
    metadata = {
        "interval": row["id"], "status": "downloaded", "source": source,
        "source_format": "jforex_native_tick_records", "bytes": len(data), "sha256": digest,
        "ticks": len(ticks), "first_utc": ticks[0][0].isoformat(), "last_utc": ticks[-1][0].isoformat(),
        "imported_utc": datetime.now(UTC).isoformat(),
        **({"source_cache_path": cache_path(cache_root, row).relative_to(cache_root).as_posix()}
           if source != "jforex_desktop_export" else {}),
        **evidence,
    }
    payload.parent.mkdir(parents=True, exist_ok=True)
    if payload.exists():
        if acquisition.file_sha256(payload) != digest:
            raise ValueError(f"Interrupted native import hash mismatch: {payload}")
    else:
        temporary = payload.with_name(payload.name + ".part-" + uuid4().hex)
        try:
            with temporary.open("xb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, payload)
        finally:
            temporary.unlink(missing_ok=True)
    acquisition.write_json_atomic(sidecar, metadata)
    return metadata


def persist_desktop_hour(data_dir: Path, row: dict, data: bytes, reference: Path, cache_root: Path) -> dict:
    ticks, comparison = compare_desktop(data, row, reference)
    if not comparison["equivalent"]:
        raise ValueError(f"Desktop CSV and native cache disagree for {row['id']}")
    return persist_native_hour(data_dir, row, data, ticks, cache_root, source="jforex_desktop_cache",
        evidence={"desktop_csv_sha256": acquisition.file_sha256(reference), "desktop_csv_comparison": comparison})


def import_desktop_cache(key: str, data_root: Path, cache: Path, references: Path) -> dict:
    data_dir = data_root / key
    acquisition.require_registered(key)
    candidates = []
    for row in acquisition.intervals_for(key):
        if any(p.exists() for p in acquisition.raw_paths(data_dir, row)):
            continue
        if acquisition.jforex_source_paths(data_dir, row)[1].exists():
            continue
        native = cache_path(cache, row)
        reference = references / row["symbol"] / row["date"] / f"{row['hour_utc']:02}.csv"
        if native.is_file() and native.stat().st_size and reference.is_file():
            candidates.append((row, native, reference))

    report = {"workstream": key, "source": "jforex_desktop_cache", "imported": [], "unresolved": []}
    if not candidates:
        return report
    plan = acquisition.plan_for(key)
    started = time.monotonic()
    with acquisition.RunLock(data_dir / "acquisition.lock"):
        attempt = ledger.start(plan["id"], {"source": report["source"],
            "plan_sha256": acquisition.plan_hash(key), "candidate_count": len(candidates),
            "operation": "pending_interval_import"})
        report["attempt"] = attempt
        run = data_dir / "runs" / attempt
        run.mkdir(parents=True)
        for row, native, reference in candidates:
            try:
                meta = persist_desktop_hour(data_dir, row, read_native(native), reference, cache)
                report["imported"].append(meta)
            except ValueError as exc:
                report["unresolved"].append({"interval": row["id"], "reason": str(exc)})
        report["import_seconds"] = time.monotonic() - started
        report["imported_ticks"] = sum(row["ticks"] for row in report["imported"])
        report["imported_bytes"] = sum(row["bytes"] for row in report["imported"])
        imported = {row["interval"] for row in report["imported"]}
        converted = 0
        for unit in acquisition.units_for(key):
            if not imported.intersection(unit["interval_ids"]):
                continue
            states = {row["id"]: acquisition._interval_status(data_dir, row) for row in unit["intervals"]}
            if acquisition._unit_ready(unit, states):
                acquisition._write_parquet_unit(key, unit, data_dir)
                converted += 1
        report["converted_units"] = converted
        report["elapsed_seconds"] = time.monotonic() - started
        manifest = run / "manifest.json"
        acquisition.write_json_atomic(manifest, report)
        summary = {k: v for k, v in report.items() if k not in ("imported", "unresolved")}
        summary.update(import_count=len(report["imported"]), unresolved_count=len(report["unresolved"]),
                       manifest_sha256=acquisition.file_sha256(manifest))
        ledger.finish(attempt, "completed" if not report["unresolved"] else "inconclusive", summary)
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("compare-samples", "import-desktop-cache"))
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--references", type=Path)
    parser.add_argument("--years", type=int, nargs="+", default=[2015])
    args = parser.parse_args(argv)
    if not args.cache.is_dir() or any(y not in range(2015, 2022) for y in args.years):
        parser.error("Use an existing JForex cache and discovery years 2015–2021")
    if args.action == "compare-samples":
        print(json.dumps(check_samples(args.data_root, args.cache, args.references, set(args.years)), indent=2))
        return
    if args.references is None or not args.references.is_dir():
        parser.error("The desktop cache import requires matching audited JForex CSVs")
    with acquisition.RunLock(args.data_root / "acquisition-process.lock"):
        for key in acquisition.PLAN_FILES:
            lock = args.data_root / key / "acquisition.lock"
            if lock.is_file() and acquisition._process_alive(int(acquisition.read_json(lock)["pid"])):
                raise RuntimeError(f"{key} acquisition already running")
        with ThreadPoolExecutor(max_workers=2) as pool:
            result = list(pool.map(lambda key: import_desktop_cache(key, args.data_root, args.cache, args.references),
                                   acquisition.PLAN_FILES))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
