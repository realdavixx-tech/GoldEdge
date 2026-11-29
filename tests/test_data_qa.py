import importlib.util
import tempfile
import unittest
from datetime import date
from pathlib import Path
from goldedge.data_qa import audit_day, bind_manifest, reconstruct, SOURCE_ID
from goldedge.continuous_full import convert_day, digest, write_json


class ManifestTests(unittest.TestCase):
    def test_missing_completed_source(self):
        with self.assertRaises(ValueError):
            bind_manifest(Path("unused"), [])

    def test_changed_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"manifest.json"
            path.write_text("{}")
            record={"plan":"DATA-CONT-002","attempt":SOURCE_ID,"status":"completed",
                    "evidence":{"manifest_sha256":"0"*64}}
            with self.assertRaisesRegex(ValueError,"Manifest/ledger hash"):
                bind_manifest(path,[record])


@unittest.skipUnless(importlib.util.find_spec("polars"),"Polars runtime required")
class DataQATests(unittest.TestCase):
    def test_day_and_tampered_candle(self):
        import polars as pl
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            raw=root/"00.csv"
            raw.write_text("timestamp_utc,bid,ask,bid_volume,ask_volume\n"
                           "2015-01-01T00:00:00Z,100,102,1,2\n"
                           "2015-01-01T00:00:00Z,101,103,1,2\n"
                           "2015-01-01T00:00:00Z,100,102,1,2\n"
                           "2015-01-01T00:01:01Z,102,104,1,2\n")
            raw.with_suffix(".sha256").write_text(digest(raw))
            folder=root/"derived"
            day=date(2015,1,1)
            row=convert_day(day,raw,folder,pl)
            result=audit_day(day,raw,folder,{**row,"status":"saved"})
            self.assertEqual(result["ticks"],4)
            self.assertEqual(result["tied_timestamp_pairs"],2)
            self.assertEqual(result["duplicate_excess_records"],1)
            self.assertEqual(result["internal_gaps_over_60s"],1)
            bars=reconstruct(pl.read_parquet(folder/"ticks.parquet"),1,pl)
            self.assertEqual(bars["open"].to_list(),[101.,103.])
            self.assertEqual(bars["high"].to_list(),[102.,103.])
            self.assertEqual(bars["close"].to_list(),[101.,103.])
            bad=folder/"M1.parquet"
            bars.with_columns((pl.col("high")+1).alias("high")).write_parquet(bad)
            with self.assertRaisesRegex(ValueError,"Output checksum"):
                audit_day(day,raw,folder,{**row,"status":"saved"})
            row["files"]["M1.parquet"]=digest(bad)
            write_json(folder/"day.json",row)
            with self.assertRaisesRegex(ValueError,"Bar mismatch"):
                audit_day(day,raw,folder,{**row,"status":"saved"})
