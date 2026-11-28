import hashlib
import tempfile
import unittest
from pathlib import Path
from goldedge.continuous import DAYS, read_day


class ContinuousTests(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(len(DAYS),5)
        self.assertEqual(str(DAYS[0]),"2019-01-07")
        self.assertEqual(str(DAYS[-1]),"2019-01-11")

    def test_day_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"00.csv"
            header="timestamp_utc,bid,ask,bid_volume,ask_volume\n"
            def write(body):
                payload=(header+body).encode()
                path.write_bytes(payload)
                path.with_suffix(".sha256").write_text(hashlib.sha256(payload).hexdigest())
            write("2019-01-07T00:00:00.001Z,1234,1235,1,2\n")
            cols,_,_=read_day(path,DAYS[0])
            self.assertEqual(cols["bid"],[1234.0])
            path.write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                read_day(path,DAYS[0])
            write("2019-01-08T00:00:00Z,1234,1235,1,2\n")
            with self.assertRaises(ValueError):
                read_day(path,DAYS[0])
            write("2019-01-07T00:00:00Z,1235,1234,1,2\n")
            with self.assertRaises(ValueError):
                read_day(path,DAYS[0])
