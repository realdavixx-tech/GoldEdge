import tempfile
import unittest
from datetime import date
from pathlib import Path
from goldedge.continuous_full import DAYS, inspect

class ContinuousFullTests(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(len(DAYS),2557)
        self.assertEqual(DAYS[0],date(2015,1,1))
        self.assertEqual(DAYS[-1],date(2021,12,31))
    def test_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            day=date(2015,1,3)
            status,path=inspect(day,root)
            self.assertEqual(status,"pending")
            path.parent.mkdir(parents=True)
            path.with_suffix(".empty").write_text("unverified")
            self.assertEqual(inspect(day,root)[0],"weekend_empty_unverified")
            path.write_text("conflict")
            with self.assertRaises(ValueError):
                inspect(day,root)
    def test_weekday_empty_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            day=date(2015,1,1)
            _,path=inspect(day,root)
            path.parent.mkdir(parents=True)
            path.with_suffix(".empty").write_text("unverified")
            with self.assertRaises(ValueError):
                inspect(day,root)

    def test_holiday_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            day=date(2015,4,3)
            _,path=inspect(day,root)
            path.parent.mkdir(parents=True)
            path.with_suffix(".holiday-empty").write_text("empty API response; closure unverified")
            self.assertEqual(inspect(day,root)[0],"holiday_empty_unverified")
            path.with_suffix(".reviewed-empty").write_text("conflict")
            with self.assertRaises(ValueError):
                inspect(day,root)

    def test_nonholiday_marker_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            day=date(2015,4,7)
            _,path=inspect(day,root)
            path.parent.mkdir(parents=True)
            path.with_suffix(".holiday-empty").write_text("unverified")
            with self.assertRaises(ValueError):
                inspect(day,root)

    def test_resume_hashes(self):
        from goldedge.continuous_full import reuse_day, digest, write_json, FRAMES
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            day=date(2015,1,1)
            raw=root/"00.csv"
            raw.write_bytes(b"synthetic")
            raw.with_suffix(".sha256").write_text(digest(raw))
            source=root/"source"
            source.mkdir()
            target=root/"target"
            self.assertIsNone(reuse_day(day,raw,source,target))
            names=["ticks.parquet",*(f"M{m}.parquet" for m in FRAMES)]
            for name in names:
                (source/name).write_bytes(name.encode())
            row={"date":str(day),"raw_sha256":digest(raw),"raw_bytes":raw.stat().st_size,
                 "ticks":1,"files":{name:digest(source/name) for name in names}}
            write_json(source/"day.json",row)
            self.assertEqual(reuse_day(day,raw,source,target),row)
            self.assertEqual(digest(target/"ticks.parquet"),row["files"]["ticks.parquet"])
            (source/"ticks.parquet").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                reuse_day(day,raw,source,root/"other")
