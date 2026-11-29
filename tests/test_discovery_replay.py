import hashlib
import io
import unittest
from datetime import date
from goldedge.discovery_replay import bounds, decode_day, flat_smoke, DiscoveryArchive
from goldedge.execution import Quote

DAY=date(2019,1,7)


class DiscoveryReplayTests(unittest.TestCase):
    def blob(self,offsets,bids=None,asks=None):
        import polars as pl
        start,_=bounds(DAY)
        n=len(offsets)
        df=pl.DataFrame({"timestamp_utc":[start+x for x in offsets],
                         "bid":bids if bids is not None else [100.]*n,
                         "ask":asks if asks is not None else [100.2]*n},
                        schema={"timestamp_utc":pl.Int64,"bid":pl.Float64,"ask":pl.Float64})
        df=df.with_columns(pl.col("timestamp_utc").cast(pl.Datetime("ms","UTC")))
        f=io.BytesIO()
        df.write_parquet(f)
        blob=f.getvalue()
        return {"date":str(DAY),"status":"saved","ticks":n,
                "files":{"ticks.parquet":hashlib.sha256(blob).hexdigest()}},blob

    def test_partition_boundaries(self):
        for d in (date(2014,12,31),date(2022,1,1),date(2024,1,1)):
            with self.assertRaises(ValueError):
                bounds(d)
            # Date check must precede archive/file access.
            with self.assertRaises(ValueError):
                DiscoveryArchive.__new__(DiscoveryArchive).day(d)
        self.assertEqual(bounds(date(2021,12,31))[1]-bounds(date(2021,12,31))[0],86400000)

    def test_decode_valid(self):
        row,blob=self.blob([0,1000,86399999])
        self.assertEqual(decode_day(DAY,row,blob).height,3)

    def test_hash_and_count(self):
        row,blob=self.blob([1000])
        with self.assertRaises(ValueError):
            decode_day(DAY,row,blob+b"x")
        row["ticks"]=2
        with self.assertRaises(ValueError):
            decode_day(DAY,row,blob)

    def test_reject_bad_timestamps(self):
        for offsets in ([0,0],[1000,0],[-1],[86400000]):
            row,blob=self.blob(offsets)
            with self.assertRaises(ValueError):
                decode_day(DAY,row,blob)

    def test_reject_bad_prices(self):
        for b,a in [(0.,1.),(101.,100.),(float("nan"),101.),(100.,float("inf")),(None,101.)]:
            row,blob=self.blob([1000],[b],[a])
            with self.assertRaises(ValueError):
                decode_day(DAY,row,blob)

    def test_empty_calendar_day(self):
        r=flat_smoke(DAY,iter(()),0)
        self.assertEqual(r["decision_statuses"],{"no_prior":288})
        self.assertEqual(r["orders_submitted"],0)

    def test_flat_integration_and_count(self):
        start,_=bounds(DAY)
        quotes=[Quote(start+299000,100.,100.2),Quote(start+599000,100.,100.2)]
        r=flat_smoke(DAY,iter(quotes),2)
        self.assertEqual(r["decision_statuses"]["flat_signal"],1)
        self.assertEqual(r["orders_submitted"],0)
        with self.assertRaises(ValueError):
            flat_smoke(DAY,iter(quotes),3)

    def test_missing_row_does_not_open_file(self):
        a=DiscoveryArchive.__new__(DiscoveryArchive)
        a.rows={DAY:{"status":"weekend_empty_unverified"}}
        status,n,q=a.day(DAY)
        self.assertEqual((status,n,list(q)),("weekend_empty_unverified",0,[]))
