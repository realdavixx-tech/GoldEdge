"""Synthetic-only price preparation benchmark; not end-to-end replay."""
import argparse
import json
import statistics
import time

from .benchmark_replay import fixture
from .execution import check
from .fast_replay import clear_caches
from .grid_replay import grid_price, grid_widen
from .native_prices import prepare_prices, reference_prices


def scalar_prices(bids, asks, stress=False):
    slip=.10 if stress else .05
    out=[]
    for b,a in zip(bids,asks,strict=True):
        if stress:
            b,a=grid_widen(b,a,2)
        out.append((b,a,grid_price(a,1,slip,.01),grid_price(b,-1,slip,.01)))
    return out


def run(days=5,ticks=10000,pattern="diverse",repeats=3):
    check(type(repeats) is int and 1<=repeats<=5,"Repeats must be 1..5")
    data=fixture(days,ticks,pattern)
    # Per-day batches, including extraction, no archive access.
    engines=("decimal","grid","native")
    times={k:[] for k in engines}
    counts={}
    for i in range(repeats):
        results={}
        for name in (engines if i%2==0 else tuple(reversed(engines))):
            clear_caches()
            start=time.perf_counter()
            out=[]
            native_counts={"base":0,"stress":0}
            for _,quotes in data:
                bids=[q.bid for q in quotes]
                asks=[q.ask for q in quotes]
                for stress in (False,True):
                    if name=="native":
                        rows,n=prepare_prices(bids,asks,stress)
                        native_counts["stress" if stress else "base"]+=n
                    else:
                        fn=reference_prices if name=="decimal" else scalar_prices
                        rows=fn(bids,asks,stress)
                    out.append(rows)
            times[name].append(time.perf_counter()-start)
            results[name]=out
            if name=="native":
                counts=native_counts
        check(results["decimal"]==results["grid"]==results["native"],
              "Price preparation equivalence failed")
    med={k:statistics.median(v) for k,v in times.items()}
    return {"status":"synthetic_price_exact_match","quotes":sum(len(q) for _,q in data),
            "pattern":pattern,"repeats":repeats,"native_rows":counts,
            "seconds":times,"median_seconds":med,
            "native_vs_grid":med["grid"]/med["native"],
            "native_vs_decimal":med["decimal"]/med["native"],
            "limits":"Price preparation only; two scenarios per quote, per-day batches, includes extraction and Python conversion. No execution replay, risk accounting, historical I/O or inference."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--days",type=int,default=5)
    p.add_argument("--ticks-per-trade",type=int,default=10000)
    p.add_argument("--pattern",choices=("repeated","diverse"),default="diverse")
    p.add_argument("--repeats",type=int,default=3)
    a=p.parse_args()
    print(json.dumps(run(a.days,a.ticks_per_trade,a.pattern,a.repeats),indent=2))


if __name__=="__main__":
    main()
