import hashlib
import tempfile
import unittest
from pathlib import Path
from goldedge.expanded import calendar, load_plan
from goldedge.jforex_bulk import verify


class BulkArchiveTests(unittest.TestCase):
    def test_empty_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(verify(Path(folder), load_plan()), 0)

    def test_verified_and_changed_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            plan = load_plan()
            file = root / next(calendar(plan))["file"]
            file.parent.mkdir(parents=True)
            file.write_bytes(b"synthetic")
            with self.assertRaises(ValueError):
                verify(root, plan)
            file.with_suffix(".sha256").write_text(
                hashlib.sha256(b"synthetic").hexdigest(), encoding="ascii")
            self.assertEqual(verify(root, plan), 1)
            file.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                verify(root, plan)
