"""Synthetic-only checkpointed independent execution jobs.
No archive, registry, or directional experiment access.
"""
import hashlib
import multiprocessing as mp
import os
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .recovery_checkpoint import encode,save_checkpoint,load_checkpoint
from .execution import check
from . import ledger


def execute(job,identity,index,item,path,crash_index):
    # Deliberate process death for engineering qualification only.
    if index==crash_index:
        os._exit(86)
    result=job(item)
    save_checkpoint(path,identity,index,result,{})
    return index


def verified(path,identity,index):
    p=load_checkpoint(path,identity,{})
    check(p["index"]==index,"Batch index mismatch")
    return p["state"]


def ordered_batches(job,items,root,identity,workers=4,crash_index=None):
    """Persist each independent result before consumption. Resume explicit.
    Single controller only; failed workers stop the run, never skip a batch.
    """
    check(type(workers) is int and 1<=workers<=16,"Workers must be 1..16")
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    identity={**identity,"code_sha256":ledger.code_hash(),"job":job.__module__+"."+job.__name__}
    pending=deque()
    def submit(pool,index,item):
        path=root/f"{index:06d}.json"
        key={**identity,"item_sha256":hashlib.sha256(encode(item)).hexdigest()}
        future=None if path.exists() else pool.submit(execute,job,key,index,item,path,crash_index)
        return index,path,key,future
    with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context("spawn")) as pool:
        source=iter(enumerate(items))
        for _ in range(2*workers):
            pair=next(source,None)
            if pair is None:
                break
            pending.append(submit(pool,*pair))
        while pending:
            index,path,key,future=pending.popleft()
            if future is not None:
                check(future.result()==index,"Worker index mismatch")
            result=verified(path,key,index)
            pair=next(source,None)
            if pair is not None:
                pending.append(submit(pool,*pair))
            yield index,result
