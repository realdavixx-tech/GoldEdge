import csv
from pathlib import Path
import tempfile
import unittest

from goldedge import historical_acquisition as acquisition
from goldedge import jforex_historical as jforex
from goldedge.jforex_sdk import pending_batches


class NativeJForexTests(unittest.TestCase):
    def test_sdk_batch_skips_verified_and_unresolved_hours_without_crossing_gaps(self):
        rows = [acquisition.interval("US100", "2015-02-10", hour) for hour in range(3, 10)]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            acquisition.write_json_atomic(acquisition.raw_paths(root, rows[1])[1],
                                          {"status": "empty_response_unverified"})
            acquisition.write_json_atomic(acquisition.jforex_source_paths(root, rows[5])[1],
                                          {"status": "downloaded"})
            batches = list(pending_batches(rows, root, 2))
            self.assertEqual([[r["hour_utc"] for r in batch] for batch in batches],
                             [[3], [5, 6], [7], [9]])

    def test_native_import_reuses_schema_and_preserves_bi5_states(self):
        row = acquisition.interval("EURUSD", "2015-02-10", 8)
        payload = acquisition.RECORD.pack(1000, 110010, 110000, 1.0, 2.0)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            reference = root / "reference.csv"
            with reference.open("w", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(("timestamp_utc", "bid", "ask", "bid_volume", "ask_volume"))
                writer.writerow(("2015-02-10T08:00:01Z", 1.1, 1.1001, 2, 1))
            meta = jforex.persist_desktop_hour(root, row, payload, reference, root)
            self.assertEqual(acquisition._interval_status(root, row)["source"], "jforex_desktop_cache")
            self.assertEqual(acquisition.load_jforex_source(root, row)[0], payload)
            self.assertEqual(meta["sha256"], acquisition.sha256(payload))
            self.assertFalse(acquisition.raw_paths(root, row)[0].exists())
            unit = {"id": "sample", "start_utc": "2015-02-10T08:00:00Z",
                    "end_utc": "2015-02-10T09:00:00Z", "intervals": [row]}
            self.assertEqual(len(acquisition._rows_for_unit(unit, root)["EURUSD"]), 1)
            raw, sidecar = acquisition.raw_paths(root, row)
            acquisition.write_json_atomic(sidecar, {"status": "empty_response_unverified"})
            with self.assertRaisesRegex(ValueError, "must be preserved"):
                jforex.persist_desktop_hour(root, row, payload, reference, root)
            self.assertEqual(acquisition._interval_status(root, row)["status"], "empty_response_unverified")
            self.assertFalse(raw.exists())
