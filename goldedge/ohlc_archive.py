"""Discovery-only OHLC adapter for the fixed OHLC30 screen.

Read only the existing 2015–2021 sources. No downloads or terminal API.
Provisional gold and EUR weekday calendars are explicitly exploratory.
Missing scheduled bars are retained and cannot seed or complete signals.
"""
from datetime import datetime, time, timedelta, UTC
from pathlib import Path
from hashlib import sha256
import json

import numpy as np

from . import historical_acquisition as acquisition
from .continuous_full import DAYS, digest
from .data_qa import SOURCE_ID, require
from .desktop_qualification import checked_records, pick_records
from .discovery_replay import decode_day
from .hyp002_runner import MANIFEST_SHA
from .retail_us100_qa import session as index_session, INVENTORY_SHA
from .qa_sessions import schedule as gold_schedule

MINUTES = {"M5":5, "M15":15, "M30":30, "H1":60}
WINDOWS = {"XAUUSD":("America/New_York",9,0,180),
           "US100":("America/New_York",9,30,360),
           "EURUSD":("Europe/London",7,0,150)}
EMPTY = (np.empty(0,dtype=np.int64),np.empty(0,dtype=np.float64))


def clock_ms(day, zone, hour, minute):
    tz = acquisition.historical_zone(zone)
    return int(datetime.combine(day,time(hour,minute),tz).timestamp()*1000)


def bars_for_window(day, start, end, frame_minutes, stamps, mid, closures=()):
    """Half-open grid, in-feed-order OHLC, exact boundary freshness diagnostics.

    A scheduled bar is unavailable with >10s edge ages, >60s internal gaps,
    no valid positive-width ticks, or partial documented closure.
    Never infer a quote across missing hours; caller supplies only verified data.
    """
    step = frame_minutes*60000
    count = (end-start)//step
    result = []
    # One vectorized boundary search per timeframe, preserving half-open order.
    edges=np.searchsorted(stamps,start+np.arange(count+1,dtype=np.int64)*step)
    for i in range(count):
        a,b = start+i*step,start+(i+1)*step
        closed = any(x<=a and b<=y for x,y in closures)
        if closed:
            continue
        overlap = any(x<b and y>a for x,y in closures)
        lo,hi = edges[i:i+2]
        t,p = stamps[lo:hi],mid[lo:hi]
        row = dict(day=str(day),open_ms=a,close_ms=b,session_bar=i+1,
                   session_last=False,O=None,H=None,L=None,C=None,ticks=int(len(t)),
                   first_ms=int(t[0]) if len(t) else None,
                   last_ms=int(t[-1]) if len(t) else None,coverage="empty")
        if overlap:
            row["coverage"]="partial_closure"
        elif len(t):
            if t[0]-a>10000 or b-t[-1]>10000:
                row["coverage"]="stale_edge"
            elif np.any(np.diff(t)>60000):
                row["coverage"]="internal_gap"
            else:
                row.update(O=float(p[0]),H=float(p.max()),L=float(p.min()),
                           C=float(p[-1]),coverage="ready")
        result.append(row)
    if result:
        result[-1]["session_last"]=True
    return result


class Archive:
    def __init__(self, local, symbol):
        self.local,self.symbol = local,symbol
        self.source_hash = sha256()
        if symbol=="XAUUSD":
            self.source = local/"data-cont-002"/"results"/SOURCE_ID
            manifest = self.source/"manifest.json"
            require(digest(manifest)==MANIFEST_SHA,"Gold source manifest differs")
            self.binding = MANIFEST_SHA
            rows = json.loads(manifest.read_text(encoding="utf-8"))["rows"]
            self.rows = {x["date"]:x for x in rows}
            require(tuple(self.rows)==tuple(map(str,DAYS)),"Gold calendar differs")
        else:
            key = "us100" if symbol=="US100" else "fx-london"
            self.source = local/"historical-acquisition"/key
            inventory = local/"historical-acquisition"/"qa"/(
                "desktop-qualification-20261202T211757Z")/(key+"-inventory.json")
            self.binding = digest(inventory)
            if symbol=="US100":
                require(self.binding==INVENTORY_SHA,"Index inventory differs")
            data = json.loads(inventory.read_text(encoding="utf-8"))
            require(not data["integrity_errors"],"Original inventory has errors")
            self.missing = {(x["date"],x["hour_utc"]) for x in data["unresolved"]
                            if x["symbol"]==symbol}
            self.hours = {(x["date"],x["hour_utc"]):x
                          for x in acquisition.intervals_for(key) if x["symbol"]==symbol}

    def ticks(self,day,start,end):
        """Intraday windows only; each fits within a UTC date."""
        require(day in DAYS,"Outside discovery")
        if self.symbol=="XAUUSD":
            row=self.rows[str(day)]
            if row["status"]!="saved":
                return EMPTY
            path=self.source/str(day.year)/str(day)/"ticks.parquet"
            blob=path.read_bytes()
            frame=decode_day(day,row,blob)
            self.source_hash.update(str(day).encode()+b"\0"+bytes.fromhex(row["files"]["ticks.parquet"]))
            t,b,a=frame["ts"].to_numpy(),frame["bid"].to_numpy(),frame["ask"].to_numpy()
            valid=(t>=start)&(t<end)&(a>b)
            return t[valid],(b[valid]+a[valid])/2
        times,prices=[],[]
        for h in range(start//3600000,(end-1)//3600000+1):
            dt=datetime.fromtimestamp(h*3600,UTC)
            k=(dt.date().isoformat(),dt.hour)
            if k not in self.hours or k in self.missing:
                continue
            row=self.hours[k]
            raw,_=pick_records(self.source,row)
            require(raw is not None,f"Previously verified hour missing: {row['id']}")
            data=checked_records(raw,row)
            self.source_hash.update(row["id"].encode()+b"\0"+sha256(raw).digest())
            t=data["ms"].astype(np.int64)+h*3600000
            valid=(t>=start)&(t<end)&(data["ask"]>data["bid"])
            times.append(t[valid])
            divisor=acquisition.MARKETS[self.symbol]["price_divisor"]
            prices.append((data["ask"][valid].astype(np.int64)+data["bid"][valid])/(2*divisor))
        return (np.concatenate(times),np.concatenate(prices)) if times else EMPTY


def build(local,symbol,timeframes,year=None):
    """Build all required intraday grids in one chronological pass per symbol."""
    archive=Archive(local,symbol)
    zone,hour,minute,length=WINDOWS[symbol]
    grids={tf:[] for tf in timeframes}
    if year is not None and year not in range(2015,2022):
        raise ValueError("Archive chunk outside discovery")
    for day in DAYS:
        if year is not None and day.year!=year:
            continue
        if day.weekday()>=5 or symbol=="US100" and index_session(day)!="full":
            continue
        start=clock_ms(day,zone,hour,minute)
        end=start+length*60000
        closures=()
        if symbol=="XAUUSD":
            closures=tuple((int(a.timestamp()*1000),int(b.timestamp()*1000))
                           for a,b,label in gold_schedule(day)
                           if label=="dated_provider_schedule")
        stamps,mid=archive.ticks(day,start,end)
        require(len(stamps)==len(mid) and np.all(stamps[1:]>=stamps[:-1]),
                "Unordered archive ticks")
        for tf in grids:
            grids[tf].extend(bars_for_window(day,start,end,MINUTES[tf],stamps,mid,closures))
    return grids,{"inventory_sha256":archive.binding,
                  "read_sources_sha256":archive.source_hash.hexdigest()}
