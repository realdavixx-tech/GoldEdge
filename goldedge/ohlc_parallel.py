"""Spawn-safe, bounded workers for the OHLC screen; no strategy changes.

Archive work partitions independent source years only. Replay work partitions
independent complete strategy paths, never years or dependent account states.
Workers write unique artifact paths; the parent owns registry and trial commits.
"""
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
import csv
import json
import multiprocessing as mp
import os
from pathlib import Path
import time
from collections import Counter

from .continuous_full import digest
from .historical_acquisition import write_json_atomic
from .ohlc_archive import build
from .ohlc_signals import evaluate_trial
from .ohlc_simulator import simulate

YEARS=tuple(range(2015,2022))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def csv_write(path,rows):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w",encoding="utf-8",newline="") as stream:
        if fields:
            w=csv.DictWriter(stream,fieldnames=fields)
            w.writeheader()
            w.writerows(rows)


@contextmanager
def worker_environment(threads):
    # Set before spawning: workers import Polars/NumPy with bounded inner pools.
    # Parent imports may already have initialized native pools.
    keys=("POLARS_MAX_THREADS","OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS")
    previous={k:os.environ.get(k) for k in keys}
    try:
        for k in keys:
            os.environ[k]=str(threads)
        yield
    finally:
        for k,v in previous.items():
            if v is None:
                os.environ.pop(k,None)
            else:
                os.environ[k]=v


def worker_results(fn,jobs,workers,threads=1):
    """Yield results as completed, bounded by the fixed job list.

    Use spawn on every platform for the actual multiprocessing path. A crashed
    child raises rather than silently finishing the batch or retrying outcomes.
    """
    if not 1<=workers<=32 or not 1<=threads<=8:
        raise ValueError("Invalid process/thread limit")
    if not jobs:
        return
    if workers==1:
        for job in jobs:
            yield fn(job)
        return
    with worker_environment(threads):
        with ProcessPoolExecutor(max_workers=min(workers,len(jobs)),
                                 mp_context=mp.get_context("spawn")) as pool:
            futures=[pool.submit(fn,job) for job in jobs]
            for f in as_completed(futures):
                yield f.result()


def archive_job(job):
    """Worker writes one independent year chunk and hash-bound metadata."""
    local,symbol,frames,year,directory,binding=job
    path=directory/f"{symbol}-{year}.json"
    check=directory/f"{symbol}-{year}-binding.json"
    ident={"run_binding":binding,"symbol":symbol,"year":year,"frames":frames}
    started=time.perf_counter()
    if check.exists():
        b=read_json(check)
        if b["identity"]!=ident or digest(path)!=b["bars_sha256"]:
            raise ValueError(f"Archive chunk integrity mismatch: {path}")
        cached=True
    else:
        grids,provenance=build(local,symbol,frames,year=year)
        write_json_atomic(path,grids)
        b={"identity":ident,"bars_sha256":digest(path),**provenance}
        write_json_atomic(check,b)
        cached=False
    return symbol,year,path,b,cached,time.perf_counter()-started


def combine_chunks(symbol,frames,chunks):
    """Calendar-ordered reduction; output independent of worker completion order."""
    if set(chunks)!=set(YEARS):
        raise ValueError(f"Incomplete year chunks for {symbol}")
    grids={tf:[] for tf in frames}
    year_sources={}
    inventory=None
    for year in YEARS:
        path,b=chunks[year]
        if digest(path)!=b["bars_sha256"]:
            raise ValueError(f"Archive chunk changed: {path}")
        if inventory is not None and inventory!=b["inventory_sha256"]:
            raise ValueError(f"Source inventory changed across {symbol} chunks")
        inventory=b["inventory_sha256"]
        year_sources[str(year)]=b["read_sources_sha256"]
        raw=read_json(path)
        if set(raw)!=set(frames):
            raise ValueError("Timeframe mismatch")
        for tf in frames:
            rows=raw[tf]
            if any(not x["day"].startswith(str(year)+"-") for x in rows):
                raise ValueError("Bar outside chunk year")
            if any(a["open_ms"]>=z["open_ms"] for a,z in zip(rows,rows[1:])):
                raise ValueError("Bar order mismatch")
            grids[tf].extend(rows)
    provenance={"inventory_sha256":inventory,"year_source_sha256":year_sources,
                "read_sources_sha256":sha256(json.dumps(year_sources,sort_keys=True,
                    separators=(",",":")).encode()).hexdigest()}
    return grids,provenance


@lru_cache(maxsize=1)
def cached_grids(path,expected_hash):
    if digest(path)!=expected_hash:
        raise ValueError("Combined bar cache changed")
    return read_json(path)


def trial_job(job):
    """Run base/stress on an entire independent trial; worker owns unique CSVs."""
    key,spec,path,expected_hash,output,meta=job
    started=time.perf_counter()
    bars=cached_grids(path,expected_hash)[spec["timeframe"]]
    if not any(row["O"] is not None for row in bars):
        result={**meta,"status":"coverage_blocked","reason":"No ready bars"}
    else:
        decisions=evaluate_trial(spec,bars)
        metrics,artifacts={},{}
        for scenario in ("base","stress"):
            metrics[scenario],trades,curve=simulate(spec,bars,scenario,decisions)
            for label,rows in (("trades",trades),("equity",curve)):
                name=f"{key}-{scenario}-{label}.csv"
                csv_write(output/name,rows)
                artifacts[name]=digest(output/name)
        result={**meta,"status":"completed","metrics":metrics,"artifacts":artifacts,
                "coverage":dict(Counter(row["coverage"] for row in bars)),
                "news":"unverified"}
    return key,result,time.perf_counter()-started
