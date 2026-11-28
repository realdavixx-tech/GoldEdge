import io
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from goldedge.acquire import obtain, run, registered_plan
from goldedge.expanded import calendar


class AcquireTests(unittest.TestCase):
    def test_cache_and_tamper(self):
        row = next(calendar(registered_plan()))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            data, origin = obtain(row, root, True, lambda *a, **k: io.BytesIO(b"original"))
            self.assertEqual((data, origin), (b"original", "download"))
            self.assertEqual(obtain(row, root, False), (b"original", "cache"))
            next(root.rglob("*.bi5")).write_bytes(b"changed")
            with self.assertRaises(ValueError):
                obtain(row, root, False)

    def test_offline_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(FileNotFoundError):
                obtain(next(calendar(registered_plan())), Path(folder), False)

    def test_throttle_stops_all_network_requests(self):
        calls = []
        def reject(url, **kwargs):
            calls.append(url)
            raise HTTPError(url, 429, "throttled", {"Retry-After": "60"}, None)
        with tempfile.TemporaryDirectory() as folder:
            rows, stopped = run(registered_plan(), Path(folder), True,
                                opener=reject, sleeper=lambda seconds: None)
        self.assertTrue(stopped)
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(rows), 448)
        self.assertEqual(rows[0]["retry_after"], "60")
        self.assertTrue(all(r["status"] == "deferred" for r in rows[1:]))
