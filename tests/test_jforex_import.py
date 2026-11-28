import tempfile
import unittest
from pathlib import Path
from goldedge.jforex_import import convert, HEADER
from goldedge.expanded import load_plan


class JForexTests(unittest.TestCase):
    def sample(self, folder, lines, header=HEADER):
        source = folder / "XAUUSD_Ticks_2015.02.10_2015.02.11.csv"
        source.write_text(",".join(header) + "\n" + "\n".join(lines) + "\n",
                          encoding="utf-8")
        return source

    def test_extract_only_scheduled_hours(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self.sample(root, ["2015.02.10 02:00:00.039,1241.732,1241.458,0.00075,0.00037",
                                        "2015.02.10 03:00:00.000,1242,1241,1,1"])
            report = convert(source, root / "output", load_plan())
            self.assertEqual(report["rows"], 2)
            self.assertEqual(report["staged_rows"], 1)
            self.assertIn("2015-02-10T02:00:00.039+00:00,1241.458,1241.732",
                          (root / "output/XAUUSD/2015-02-10/02.csv").read_text())
            self.assertEqual(report, convert(source, root / "output", load_plan()))

    def test_wrong_timezone(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self.sample(root, ["2015.02.10 02:00:00.039,2,1,1,1"],
                                 ["Time (EET)", *HEADER[1:]])
            with self.assertRaises(ValueError):
                convert(source, root / "output", load_plan())

    def test_reserved_row_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self.sample(root, ["2015.02.10 02:00:00.039,2,1,1,1",
                                        "2024.02.10 02:00:00.039,2,1,1,1"])
            with self.assertRaises(ValueError):
                convert(source, root / "output", load_plan())
            self.assertFalse((root / "output").exists())

    def test_crossed_quote_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self.sample(root, ["2015.02.10 02:00:00.039,1,2,1,1"])
            with self.assertRaises(ValueError):
                convert(source, root / "output", load_plan())
