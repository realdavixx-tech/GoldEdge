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
