"""Synthetic release tests; no actual historical or central registry access."""
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from goldedge import ledger
from goldedge.price_action_discovery import screen_family, write_new
from goldedge import price_action_release as release


class ReleaseTests(unittest.TestCase):

    def test_plan_and_matrix_frozen(self):
        spec = release.plan()
        self.assertEqual(spec["id"], release.PLAN_ID)
        self.assertEqual(spec["trial_budget"], 14)
        self.assertEqual(len(spec["matrix"]), 14)
        self.assertEqual(spec["workers"], 16)
        self.assertFalse(spec["live_execution_allowed"])
        self.assertFalse(spec["reserved_validation_allowed"])
        self.assertEqual(release.plan_hash(spec), release.plan_hash(release.plan()))

    def test_invalid_approval_and_hash_block_before_access(self):
        with patch.object(release, "git") as git, patch.object(
                release, "verify_inventory") as verify, patch.object(
                ledger, "register") as register:
            with self.assertRaisesRegex(ValueError, "approval"):
                release.execute("missing", "commit", "hash", "")
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                release.execute("missing", "commit", "hash", release.APPROVAL)
            git.assert_not_called()
            verify.assert_not_called()
            register.assert_not_called()

    def test_exact_artifact_hashes_and_day_order(self):
        day = date(2015, 1, 2)
        with TemporaryDirectory() as d, patch.object(
                release, "weekdays", return_value=iter([day])):
            root = Path(d)
            p = root/"2015-01-02.json"
            digest = write_new(p, {"synthetic": True})
            summary = {"day_files": [(str(day), digest)]}
            expected = write_new(root/"summary.json", summary)
            self.assertEqual(release.verify_outputs(root, summary), expected)
        with TemporaryDirectory() as d, patch.object(
                release, "weekdays", return_value=iter([day])):
            root = Path(d)
            p = root/"2015-01-02.json"
            digest = write_new(p, {"synthetic": True})
            summary = {"day_files": [(str(day), digest)]}
            write_new(root/"summary.json", summary)
            p.write_text("changed")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                release.verify_outputs(root, summary)

    def test_single_attempt_preserved_on_failure(self):
        with TemporaryDirectory() as d:
            root = Path(d).resolve()
            local = root/"local"
            (local/"research"/"BOOK-010").mkdir(parents=True)
            db = local/"synthetic.sqlite3"
            with ledger.connection(db) as con:
                con.execute("SELECT 1")
            # Explicitly close the initial connection (SQLite's context
            # manager handles transactions, not the connection itself).
            con.close()
            before = sha256(db.read_bytes()).hexdigest()
            spec = release.plan()
            approved = release.plan_hash(spec)
            with patch.object(release, "preflight",
                              return_value=(root, db, spec, "commit", "code")), patch.object(
                    release, "REGISTRY_BEFORE", before), patch.object(
                    release, "verify_inventory", side_effect=ValueError("synthetic corrupt input")), patch.object(
                    ledger, "code_hash", return_value="code"):
                with self.assertRaisesRegex(ValueError, "synthetic corrupt input"):
                    release.execute(root, "commit", approved, release.APPROVAL)
            rows = list(ledger.history(db=db))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["plan"], release.PLAN_ID)
            self.assertEqual(rows[0]["status"], "error")
            self.assertFalse(rows[0]["evidence"]["retry_allowed"])
            self.assertTrue((root/rows[0]["evidence"]["output"]).is_dir())
            self.assertFalse((local/"book010-discovery.lock").exists())
            with self.assertRaisesRegex(ValueError, "already attempted"):
                ledger.start(release.PLAN_ID, {}, db=db, once=True)

    def test_triage_requires_common_support_and_stress(self):
        rows = []
        for y in range(2015, 2022):
            for d in range(1, 11):
                rows.append({
                    "date": f"{y}-01-{d:02d}", "status": "observed_complete",
                    "closed_trades": 2, "net_usd": Decimal("12"),
                    "long_matched_usd": Decimal("1"),
                })
        matrix = {"DD-"+s: [dict(r) for r in rows] for s in (
            "primary", "conservative", "stress")}
        result = screen_family(matrix, "DD")
        self.assertEqual(result["status"], "interesting_for_followup")
        self.assertFalse(result["promotion_allowed"])
        for r in matrix["DD-stress"]:
            r["net_usd"] = Decimal("-1")
        self.assertEqual(screen_family(matrix, "DD")["status"], "no_priority")
        matrix["DD-stress"][0]["status"] = "incomplete"
        self.assertEqual(screen_family(matrix, "DD")["common_days"], 69)
        for r in matrix["DD-stress"][:10]:
            r["status"] = "incomplete"
        self.assertEqual(screen_family(matrix, "DD")["status"],
                         "insufficient_evidence")


if __name__ == "__main__":
    unittest.main()
