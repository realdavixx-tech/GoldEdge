"""Streaming replay recorder; no market access or strategy evaluation."""
import json
from contextlib import ExitStack
from pathlib import Path
from .execution import check


class ReplayRecorder:
    """Persist every event/trade; aggregate equity in fixed UTC time buckets.

    Every mark still updates account extrema and guard before recording.
    Bucket OHLC plus exact observed trough/drawdown is not a full tick path.
    Files are exclusive-create; failed runs retain partial evidence.
    """
    def __init__(self,folder,bucket_ms=60000):
        check(type(bucket_ms) is int and bucket_ms>0,"Invalid equity bucket")
        self.folder=Path(folder)
        self.bucket_ms=bucket_ms
        self.stack=None
        self.files={}
        self.bucket=None
        self.counts=dict(events=0,trades=0,decisions=0,equity_marks=0,equity_buckets=0)
        self.used=False
        self.last_mark_ts=None

    def __enter__(self):
        check(not self.used,"Recorder is one-shot")
        self.used=True
        self.folder.mkdir(parents=True,exist_ok=False)
        self.stack=ExitStack()
        try:
            for name in ("events","trades","decisions","equity_buckets"):
                self.files[name]=self.stack.enter_context(
                    (self.folder/(name+".jsonl")).open("x",encoding="utf-8",newline="\n"))
        except BaseException:
            self.stack.close()
            self.stack=None
            raise
        return self

    def _line(self,name,row):
        self.files[name].write(json.dumps(row,allow_nan=False,separators=(",",":"))+"\n")
        self.counts[name]+=1

    def _flush(self):
        if self.bucket is not None:
            self._line("equity_buckets",self.bucket)
            self.bucket=None

    def write(self,channel,row):
        check(self.stack is not None,"Recorder not open")
        if channel in ("events","trades","decisions"):
            self._line(channel,row)
            return
        check(channel=="equity_curve","Unknown record channel")
        t=row["ts"]
        check(self.last_mark_ts is None or t>=self.last_mark_ts,"Equity clock rewind")
        self.last_mark_ts=t
        key=t//self.bucket_ms*self.bucket_ms
        equity=row["equity"]
        if self.bucket is not None and self.bucket["bucket_ms"]!=key:
            self._flush()
        if self.bucket is None:
            self.bucket={"bucket_ms":key,"first_ms":t,"last_ms":t,
                         "open":equity,"high":equity,"low":equity,"close":equity,
                         "balance_close":row["balance"],"max_drawdown":row["drawdown"],"marks":0}
        b=self.bucket
        b["last_ms"]=t
        b["high"]=max(b["high"],equity)
        b["low"]=min(b["low"],equity)
        b["close"]=equity
        b["balance_close"]=row["balance"]
        b["max_drawdown"]=max(b["max_drawdown"],row["drawdown"])
        b["marks"]+=1
        self.counts["equity_marks"]+=1

    def __exit__(self,typ,value,tb):
        try:
            self._flush()
        finally:
            self.stack.close()
            self.stack=None
        return False
