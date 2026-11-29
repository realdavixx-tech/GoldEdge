"""Recovery infrastructure, not yet connected to historical execution."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
from . import ledger

ATTEMPT="770f2e52-1c2d-4cce-8a1e-7c9ffce9d806"
FILES=("base_active_marks.csv.gz","stress_active_marks.csv.gz","decisions.jsonl")


def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def encode(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")


def atomic_json(path,value):
    """Flush file before same-directory atomic replacement; no power-loss guarantee."""
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix=".pending-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(encode(value))
            f.flush()
            os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def save_checkpoint(path,identity,index,state,artifacts):
    if type(index) is not int or index<0:
        raise ValueError("Invalid checkpoint index")
    payload={"schema":1,"identity":identity,"index":index,"state":state,
             "artifacts":{str(k):digest(v) for k,v in artifacts.items()}}
    atomic_json(path,{"payload":payload,"sha256":hashlib.sha256(encode(payload)).hexdigest()})


def load_checkpoint(path,identity,artifacts):
    envelope=json.loads(Path(path).read_bytes())
    payload=envelope["payload"]
    if hashlib.sha256(encode(payload)).hexdigest()!=envelope["sha256"]:
        raise ValueError("Checkpoint checksum mismatch")
    if payload["schema"]!=1 or payload["identity"]!=identity:
        raise ValueError("Checkpoint identity mismatch")
    if type(payload["index"]) is not int or payload["index"]<0:
        raise ValueError("Invalid checkpoint index")
    if payload["artifacts"]!={str(k):digest(v) for k,v in artifacts.items()}:
        raise ValueError("Checkpoint artifact mismatch")
    return payload


def record_incident(folder,db=ledger.DB):
    folder=Path(folder)
    if folder.name!=ATTEMPT:
        raise ValueError("Unexpected incident folder")
    rows=[r for r in ledger.history(db) if r["attempt"]==ATTEMPT and r["plan"]=="HYP-004"]
    if len(rows)!=1 or rows[0]["status"]!="unfinished":
        raise ValueError("Expected original unfinished HYP-004 attempt")
    if {p.name for p in folder.iterdir()}!=set(FILES):
        raise ValueError("Unexpected incident artifacts; review manually")
    evidence={"attempt":ATTEMPT,"classification":"operator_reported_native_crash",
              "exit_code":-1073741819,"exception_hex":"0xc0000005",
              "fault_module":"python313.dll","fault_offset":"0x242a91",
              "local_time":"2026-11-29 18:27:13","last_reported_progress":1700,
              "last_recorded_decision_date":"2019-10-21",
              "root_cause":"unconfirmed","strategy_conclusion":None,
              "original_metadata":rows[0]["metadata"],
              "files":{name:{"sha256":digest(folder/name),"bytes":(folder/name).stat().st_size} for name in FILES},
              "limitations":"Hashes preserve partial bytes only; no gzip completeness, trade or checkpoint validity claimed."}
    # Separate incident evidence; never overwrite the original files.
    target=folder.parent/(ATTEMPT+".incident.json")
    if target.exists():
        if json.loads(target.read_bytes())!=evidence:
            raise ValueError("Existing incident evidence differs")
    else:
        atomic_json(target,evidence)
    ledger.finish(ATTEMPT,"error",{"incident_sha256":digest(target),"classification":evidence["classification"],
                                    "trading_suitability":"inconclusive"},db)
    return {"status":"incident_recorded","attempt":ATTEMPT,"incident_sha256":digest(target)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record-interrupted-hyp004",action="store_true")
    p.add_argument("--confirm-process-stopped",action="store_true")
    a=p.parse_args()
    if not (a.record_interrupted_hyp004 and a.confirm_process_stopped):
        p.error("Explicit incident action and stopped-process confirmation required")
    print(json.dumps(record_incident(ledger.ROOT/"local"/"hyp-004"/"results"/ATTEMPT),indent=2))


if __name__=="__main__":
    main()
