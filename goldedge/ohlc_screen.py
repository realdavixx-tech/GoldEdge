"""Run the frozen intraday portion of OHLC Screen 30 on local archives.

No network, reserved partitions or broker connection. Explicit authorization
is required. Cached bar files and completed trial results are hash checked.
One controller, sequential trials; no claim of parallel speedup.
"""
import argparse
import csv
from collections import Counter
import json
from pathlib import Path
import time

from . import ledger
from .continuous_full import digest
from .historical_acquisition import RunLock, write_json_atomic
from .ohlc_archive import build
from .ohlc_signals import MANIFEST, load_trials, trial_digest, evaluate_trial
from .ohlc_simulator import simulate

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


def run(local,output):
    output.mkdir(parents=True,exist_ok=True)
    with RunLock(output/"run.lock"):
        run_locked(local,output)


def run_locked(local,output):
    started=time.monotonic()
    trials=load_trials()
    binding={"manifest_sha256":digest(MANIFEST),"code_sha256":ledger.code_hash(),
             "local":str(local),"plan":PLAN}
    identity=output/"binding.json"
    if identity.exists():
        if json.loads(identity.read_text(encoding="utf-8"))!=binding:
            raise ValueError("Frozen run identity differs. Do not mix attempts.")
    else:
        write_json_atomic(identity,binding)
    db=output/"registry.sqlite3"
    ledger.register(PLAN,db)
    histories=[h for h in ledger.history(db) if h["attempt"]]
    if len(histories)>1:
        raise ValueError("Unexpected multiple batch attempts")
    if histories:
        h=histories[0]
        if h["metadata"].get("manifest_sha256")!=binding["manifest_sha256"] or h["metadata"]["code_sha256"]!=binding["code_sha256"]:
            raise ValueError("Registry identity mismatch")
        if h["status"]!="unfinished":
            if h["status"]=="completed" and digest(output/"report.json")==h["evidence"]["report_sha256"]:
                print("Verified completed batch:",output/"leaderboard.csv",flush=True)
                return
            raise ValueError("Batch attempt is closed or report differs")
        attempt=h["attempt"]
    else:
        attempt=ledger.start(PLAN["id"],binding,db)

    # Freeze all usable bar inputs before examining candidate returns.
    caches={}
    errors={}
    for symbol in ("XAUUSD","US100","EURUSD"):
        frames=sorted({s["timeframe"] for key,s in trials.items()
                       if key not in BLOCKED and s["instrument"]==symbol})
        path=output/(symbol+"-bars.json")
        check=output/(symbol+"-bars-binding.json")
        try:
            if check.exists():
                b=json.loads(check.read_text(encoding="utf-8"))
                if digest(path)!=b["bars_sha256"]:
                    raise ValueError("Cached bar hash differs")
                if b["run_binding"]!=binding:
                    raise ValueError("Cached bar run identity differs")
            else:
                print("Building",symbol,frames,flush=True)
                bars,provenance=build(local,symbol,frames)
                write_json_atomic(path,bars)
                b={"run_binding":binding,"bars_sha256":digest(path),**provenance}
                write_json_atomic(check,b)
            caches[symbol]=(path,b)
            print("Verified bars",symbol,flush=True)
        except Exception as exc:
            errors[symbol]=str(exc)
            print("Source blocked",symbol,exc,flush=True)
    input_identity={s:b for s,(_,b) in caches.items()}
    inputs=output/"inputs.json"
    snapshot={"sources":input_identity,"errors":errors}
    if inputs.exists():
        if json.loads(inputs.read_text(encoding="utf-8"))!=snapshot:
            raise ValueError("Source availability changed after input freeze")
    else:
        write_json_atomic(inputs,snapshot)

    results=[]
    loaded_symbol=None
    grids=None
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
            symbol=spec["instrument"]
            try:
                if loaded_symbol!=symbol:
                    grids=json.loads(caches[symbol][0].read_text(encoding="utf-8"))
                    loaded_symbol=symbol
                bars=grids[spec["timeframe"]]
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
            except Exception as exc:
                result={**meta,"status":"error","reason":str(exc)}
        if not path.exists():
            write_json_atomic(path,result)
        results.append(result)
        print(key,result["status"],
              result.get("metrics",{}).get("stress",{}).get("net_usd",result.get("reason","")),
              flush=True)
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
    args=parser.parse_args()
    run(args.local.resolve(),args.output.resolve())


if __name__=="__main__":
    main()
