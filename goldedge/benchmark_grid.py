"""Synthetic-only grid arithmetic benchmark."""
import argparse
import json
import tempfile
import time
import statistics
from pathlib import Path
from .benchmark_replay import fixture
from .profile_replay import replay_gzip
from .hyp002_runner import ScenarioRun
from .fast_replay import FastScenarioRun, clear_caches
from .grid_replay import GridScenarioRun
from .execution import check


def run(days=5,ticks=10000,pattern="diverse",repeats=3):
    check(1<=repeats<=5,"Repeats must be 1..5")
    data=fixture(days,ticks,pattern)
    engines=(("reference",ScenarioRun),("cached",FastScenarioRun),("grid",GridScenarioRun))
    times={name:[] for name,_ in engines}
    expected=None
    with tempfile.TemporaryDirectory(prefix="goldedge-grid-") as temp:
        for i in range(repeats):
            for name,cls in (engines if i%2==0 else tuple(reversed(engines))):
                clear_caches()
                start=time.perf_counter()
                result,_=replay_gzip(data,cls,Path(temp)/f"{i}-{name}")
                times[name].append(time.perf_counter()-start)
                if expected is None:
                    expected=result
                check(result==expected,"Grid equivalence failed")
    med={k:statistics.median(v) for k,v in times.items()}
    return {"status":"synthetic_exact_match","quotes":sum(len(qs) for _,qs in data),
            "pattern":pattern,"repeats":repeats,"seconds":times,"median_seconds":med,
            "grid_vs_cached":med["cached"]/med["grid"],
            "grid_vs_reference":med["reference"]/med["grid"],
            "limits":"Synthetic only; gzip and hashing included; excludes archive loading and inference. Python grid prototype, not compiled."}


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
