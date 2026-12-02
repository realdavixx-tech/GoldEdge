import tempfile
import unittest
from pathlib import Path

from goldedge import historical_acquisition as a
from goldedge import jforex_historical as j

try:
    from goldedge.desktop_qualification import checked_records
except ImportError:
    checked_records = None


@unittest.skipIf(checked_records is None, "Desktop qualification dependencies unavailable")
class DesktopQualificationTests(unittest.TestCase):
    def test_native_decoder_and_recovery_of_unresolved_bi5(self):
        row = a.interval("EURUSD", "2015-02-10", 8)
        tick = a.RECORD.pack(1000, 110010, 110000, 1, 2)
        self.assertEqual(len(checked_records(tick + tick, row)), 2)
        with self.assertRaises(ValueError):
            checked_records(tick + tick[:-1], row)
        with self.assertRaises(ValueError):
            checked_records(tick + a.RECORD.pack(999, 110010, 110000, 1, 2), row)
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            _, sidecar = a.raw_paths(root, row)
            unresolved = {"status": "empty_response_unverified"}
            a.write_json_atomic(sidecar, unresolved)
            ticks = a.decode_tick_records(tick, "EURUSD", "2015-02-10", 8)
            j.persist_native_hour(root, row, tick, ticks, root,
                                  source="jforex_desktop_export", evidence={})
            self.assertEqual(a.read_json(sidecar), unresolved)
            self.assertEqual(a._interval_status(root, row)["source"], "jforex_desktop_export")
            unit = {"id": "sample", "start_utc": "2015-02-10T08:00:00Z",
                    "end_utc": "2015-02-10T09:00:00Z", "intervals": [row]}
            self.assertEqual(a._rows_for_unit(unit, root)["EURUSD"], ticks)
