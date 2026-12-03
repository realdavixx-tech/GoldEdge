"""Run the frozen intraday portion of OHLC Screen 30 on local archives.

No network, reserved partitions or broker connection. Explicit authorization
is required. Cached bar files and completed trial results are hash checked.
One controller, independent archive-year and full-trial workers.
"""
import argparse
import csv
from collections import Counter
import json
import os
from pathlib import Path
import time

from . import ledger
from .continuous_full import digest
from .historical_acquisition import RunLock, write_json_atomic
from .ohlc_signals import MANIFEST, load_trials, trial_digest
from .data_qa import SOURCE_ID
from .ohlc_parallel import (YEARS, archive_job, combine_chunks, worker_results,
                            trial_job)

BLOCKED={"OHLC30-03":"daily gold holding-period calendar/coverage unresolved",
         "OHLC30-06":"daily gold holding-period calendar/coverage unresolved",
         "OHLC30-28":"daily gold holding-period calendar/coverage unresolved",
         "OHLC30-24":"historical index cash adjustments unresolved",
         "OHLC30-25":"historical index cash adjustments unresolved"}
PLAN={
    "id":"OHLC-SCREEN-30-INTRADAY-001",
    "kind":"exploratory OHLC discovery screen",
    "question":"Which frozen OHLC30 configurations merit more accurate tick-level investigation?",
    "inputs":"Fixed PR99 manifest; verified local 2015–2021 sources only. Intraday grids; all five blocked IDs remain in the family.",
    "method":"PR99 signals, next-bar fills and brackets. Max lots 100 gold, 1000 index, 50 EUR; modeled fixed costs and risk. Gold and EUR provisional weekday calendars; index full equity cash sessions. News unverified. Missing scheduled bars retained; no implicit closure. Daily/adjustment-dependent configurations blocked. Midpoint interior exit and control marks are modeled. Equity uses opening/closing observations. Unintended carry has unknown financing.",
    "decision_rule":"All results descriptive. Flag at most five for further investigation, not promotion: both scenarios >=100 closed trades, positive absolute net and matched-long uplift, stress >=4 positive years, both observed drawdown proxies <=5000 USD, no terminal unresolved, missing-exposure or unintended overnight trades. Rank qualifying rows by stress expectancy R then stress net then ID. Display all other rows including failures and blocked IDs. Preserve all prior experiments and do not optimize.",
}


def candidate(result):
    if result["status"]!="completed":
        return False
    a,b=(result["metrics"][s] for s in ("base","stress"))
    return (all(x["trades"]>=100 and x["net_usd"]>0
                and x["net_usd"]>x["control_net_usd"]
                and x["marked_drawdown_proxy_usd"]<=5000
                and not x["counts"].get("unresolved_trades",0)
                and not x["missing_exposure_trades"]
                and not x["unintended_overnight_trades"] for x in (a,b))
            and sum(v>0 for v in b["annual"].values())>=4)


def csv_write(path,rows):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w",encoding="utf-8",newline="") as stream:
        if fields:
            w=csv.DictWriter(stream,fieldnames=fields)
            w.writeheader()
            w.writerows(rows)


def run(local,output,workers=16,archive_workers=8,polars_threads=2):
    if (output / "registry.sqlite3").exists():
        raise ValueError("Historical output registry: preserve this run; do not rerun")
    output.mkdir(parents=True,exist_ok=True)
    with RunLock(output/"run.lock"):
        run_locked(local,output,workers,archive_workers,polars_threads)


def run_locked(local,output,workers=16,archive_workers=8,polars_threads=2):
    started=time.monotonic()
    trials=load_trials()
    binding={"manifest_sha256":digest(MANIFEST),"code_sha256":ledger.code_hash(),
             "local":str(local),"output":str(output.resolve()),"plan":PLAN}
    identity=output/"binding.json"
    if identity.exists():
        if json.loads(identity.read_text(encoding="utf-8"))!=binding:
            raise ValueError("Frozen run identity differs. Do not mix attempts.")
    else:
        write_json_atomic(identity,binding)
    db=ledger.DB
    ledger.register(PLAN,db)
    histories=[h for h in ledger.history(db) if h["attempt"] and h["plan"]==PLAN["id"]]
    if len(histories)>1:
        raise ValueError("Unexpected multiple batch attempts")
    if histories:
        h=histories[0]
        if not all(h["metadata"].get(key)==value for key,value in binding.items()):
            raise ValueError("Registry identity mismatch")
        if h["status"]!="unfinished":
            if h["status"]=="completed" and digest(output/"report.json")==h["evidence"]["report_sha256"]:
                print("Verified completed batch:",output/"leaderboard.csv",flush=True)
                return
            raise ValueError("Batch attempt is closed or report differs")
        attempt=h["attempt"]
    else:
        attempt=ledger.start(PLAN["id"],binding,db,once=True)

    # Freeze all usable bar inputs before examining candidate returns.
    archive_started=time.monotonic()
    caches={}
    errors={}
    pending_archives=[]
    chunks={}
    frames_by_symbol={}
    chunk_dir=output/"archive-chunks"
    chunk_dir.mkdir(exist_ok=True)
    for symbol in ("XAUUSD","US100","EURUSD"):
        frames=sorted({s["timeframe"] for key,s in trials.items()
                       if key not in BLOCKED and s["instrument"]==symbol})
        frames_by_symbol[symbol]=frames
        path=output/(symbol+"-bars.json")
        check=output/(symbol+"-bars-binding.json")
        if check.exists():
            b=json.loads(check.read_text(encoding="utf-8"))
            if b["run_binding"]!=binding or digest(path)!=b["bars_sha256"]:
                raise ValueError(f"Combined bar cache integrity mismatch: {symbol}")
            caches[symbol]=(path,b)
            print("Reused verified bars",symbol,flush=True)
            continue
        key="us100" if symbol=="US100" else "fx-london"
        source=(local/"data-cont-002"/"results"/SOURCE_ID/"manifest.json"
                if symbol=="XAUUSD" else
                local/"historical-acquisition"/"qa"/
                "desktop-qualification-20261202T211757Z"/(key+"-inventory.json"))
        if not source.is_file():
            errors[symbol]="Required original archive manifest/inventory unavailable: "+str(source)
            print("Source blocked",symbol,errors[symbol],flush=True)
            continue
        chunks[symbol]={}
        pending_archives.extend((local,symbol,frames,year,chunk_dir,binding) for year in YEARS)
    # Parallelism across independent years cannot affect indicator warm-up:
    # merge full calendar-ordered grids before evaluating any trial.
    # Fail closed on source integrity exceptions, not as ordinary coverage gaps.
    print("Archive jobs",len(pending_archives),"workers",archive_workers,flush=True)
    for symbol,year,path,b,cached,elapsed in worker_results(
            archive_job,pending_archives,archive_workers,polars_threads):
        chunks[symbol][year]=(path,b)
        print("Archive",symbol,year,"cached" if cached else "built",
              f"{elapsed:.2f}s",flush=True)
    for symbol,items in chunks.items():
        path=output/(symbol+"-bars.json")
        check=output/(symbol+"-bars-binding.json")
        bars,provenance=combine_chunks(symbol,frames_by_symbol[symbol],items)
        write_json_atomic(path,bars)
        b={"run_binding":binding,"bars_sha256":digest(path),**provenance}
        write_json_atomic(check,b)
        caches[symbol]=(path,b)
        print("Verified bars",symbol,flush=True)
    archive_elapsed=time.monotonic()-archive_started
    input_identity={s:b for s,(_,b) in caches.items()}
    inputs=output/"inputs.json"
    snapshot={"sources":input_identity,"errors":errors}
    if inputs.exists():
        if json.loads(inputs.read_text(encoding="utf-8"))!=snapshot:
            raise ValueError("Source availability changed after input freeze")
    else:
        write_json_atomic(inputs,snapshot)

    replay_started=time.monotonic()
    results_by_id={}
    pending_trials=[]
    for key,spec in trials.items():
        path=output/(key+".json")
        meta={"id":key,"instrument":spec["instrument"],"timeframe":spec["timeframe"],
              "template":spec["template"],"resolved_sha256":trial_digest(spec),
              "attempt":attempt,"inputs_sha256":digest(inputs)}
        if path.exists():
            result=json.loads(path.read_text(encoding="utf-8"))
            if any(result.get(k)!=v for k,v in meta.items()):
                raise ValueError("Existing trial identity differs: "+key)
            for name,hsh in result.get("artifacts",{}).items():
                if digest(output/name)!=hsh:
                    raise ValueError("Existing trial artifact differs: "+name)
        elif key in BLOCKED or spec["instrument"] in errors:
            result={**meta,"status":"coverage_blocked",
                    "reason":BLOCKED.get(key,errors.get(spec["instrument"]))}
        else:
            cache,cache_binding=caches[spec["instrument"]]
            pending_trials.append((key,spec,cache,cache_binding["bars_sha256"],output,meta))
            continue
        if not path.exists():
            write_json_atomic(path,result)
        results_by_id[key]=result
        print(key,result["status"],"reused or blocked",flush=True)

    # Independent trial paths use separate processes. All years and both
    # cost scenarios of one trial stay together. The parent commits each
    # completed result immediately; no concurrent writes to the registry.
    pending_trials.sort(key=lambda job:(job[1]["instrument"],job[1]["timeframe"],job[0]))
    print("Trial jobs",len(pending_trials),"workers",workers,flush=True)
    for key,result,elapsed in worker_results(trial_job,pending_trials,workers,1):
        for name,hsh in result.get("artifacts",{}).items():
            if digest(output/name)!=hsh:
                raise ValueError("Worker artifact differs: "+name)
        write_json_atomic(output/(key+".json"),result)
        results_by_id[key]=result
        print(key,result["status"],
              result.get("metrics",{}).get("stress",{}).get("net_usd",result.get("reason","")),
              f"{elapsed:.2f}s",flush=True)
    results=[results_by_id[key] for key in trials]
    replay_elapsed=time.monotonic()-replay_started
    finalists=sorted((x for x in results if candidate(x)),
                     key=lambda x:(-x["metrics"]["stress"]["expectancy_r"],
                                   -x["metrics"]["stress"]["net_usd"],x["id"]))[:5]
    shortlisted={x["id"] for x in finalists}
    ranked=sorted(results,key=lambda x:(x["status"]!="completed",
                  -x.get("metrics",{}).get("stress",{}).get("net_usd",0),x["id"]))
    leaderboard=[]
    for result in ranked:
        row={k:result[k] for k in ("id","instrument","timeframe","template","status")}
        row["shortlisted"]=result["id"] in shortlisted
        row["reason"]=result.get("reason","")
        for scenario,m in result.get("metrics",{}).items():
            for field in ("trades","net_usd","return_pct","gross_usd","costs_usd",
                          "control_net_usd","expectancy_usd","expectancy_r","win_rate",
                          "profit_factor","marked_drawdown_proxy_usd",
                          "closed_daily_sharpe_proxy","missing_exposure_trades",
                          "unintended_overnight_trades"):
                row[scenario+"_"+field]=m[field]
            row[scenario+"_cost_vetoes"]=m["counts"].get("cost_veto",0)
            row[scenario+"_unresolved"]=m["counts"].get("unresolved_trades",0)
        leaderboard.append(row)
    csv_write(output/"leaderboard.csv",leaderboard)
    if ledger.code_hash()!=binding["code_sha256"] or digest(MANIFEST)!=binding["manifest_sha256"]:
        raise ValueError("Code or specification changed during run")
    report={"attempt":attempt,"plan":PLAN,"binding":binding,"input_sha256":digest(inputs),
            "leaderboard_sha256":digest(output/"leaderboard.csv"),
            "status_counts":dict(Counter(x["status"] for x in results)),
            "shortlist":[x["id"] for x in finalists],"results":results,
            "elapsed_seconds":time.monotonic()-started,
            "performance":{"logical_cpus":os.cpu_count(),"archive_workers":archive_workers,
                           "trial_workers":workers,"archive_native_threads_per_worker":polars_threads,
                           "archive_seconds":archive_elapsed,"replay_seconds":replay_elapsed},
            "limitations":"Exploratory OHLC modeled fills, not executable tick-level results. Provisional gold/FX calendars, unverified news, sampled equity, no FTMO account/path claims. Missing exposure can invalidate apparent performance."}
    write_json_atomic(output/"report.json",report)
    ledger.finish(attempt,"completed",{"report_sha256":digest(output/"report.json")},db)
    print("Completed",report["status_counts"],"shortlist",report["shortlist"],flush=True)
    print("Leaderboard:",output/"leaderboard.csv",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local",type=Path,required=True,help="Primary checkout's local directory")
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--confirm-authorized",action="store_true",required=True)
    parser.add_argument("--workers",type=int,default=min(16,os.cpu_count() or 1))
    parser.add_argument("--archive-workers",type=int,default=min(8,os.cpu_count() or 1))
    parser.add_argument("--polars-threads",type=int,default=2)
    args=parser.parse_args()
    if not 1<=args.workers<=32 or not 1<=args.archive_workers<=32 or not 1<=args.polars_threads<=8:
        parser.error("Workers must be 1..32 and native threads 1..8")
    if args.archive_workers*args.polars_threads>max(1,os.cpu_count() or 1):
        parser.error("Archive worker/native-thread product exceeds logical CPU count")
    run(args.local.resolve(),args.output.resolve(),args.workers,args.archive_workers,args.polars_threads)


if __name__=="__main__":
    main()
