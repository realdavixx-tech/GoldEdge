"""Disposable V2.1 fixtures. No Codex, Git actions or research data."""
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from automation.engineering_manifest import QualificationError, decode_manifest, parse_manifest
from automation.engineering_qualification import fixture_workspace, preview

EXAMPLE = Path(__file__).resolve().parents[1] / "automation" / "engineering_manifest.example.json"


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def test_preview_contract(self):
        manifest = parse_manifest(self.raw)
        plan = preview(manifest)
        self.assertEqual(plan["worker_execution"], "disabled")
        self.assertEqual(plan["os_isolation"], "unqualified")
        self.assertEqual(plan["writable_roots"], ["fixture/"])
        self.assertEqual(plan["manifest_sha256"], manifest.digest)

    def test_paths_reject_windows_and_posix_escape_variants(self):
        for path in ("../outside.txt", "fixture/../outside.txt", "/fixture/a.txt",
                     "C:/fixture/a.txt", "C:a.txt", "//server/share/a.txt",
                     "fixture\\a.txt", "fixture/a.txt:stream", "fixture/Con.txt",
                     "fixture/con.txt", "fixture/lpt1.txt", "fixture/aux/a.txt",
                     "fixture/.git/config.json", "fixture./a.txt", "fixture/a.txt ",
                     "fixture//a.txt", "fixture/registry.json", "fixture/data/a.txt",
                     "fixture/a.exe", "fixture/Readme.txt"):
            with self.subTest(path=path), self.assertRaises(QualificationError):
                parse_manifest({**self.raw, "permitted_paths": [path]})

    def test_prohibited_paths_and_overlap(self):
        for updates in ({"prohibited_paths": ["fixture"]},
                        {"permitted_paths": ["fixture/a.txt", "fixture/a.txt"]},
                        {"permitted_paths": ["fixture/a.json", "fixture/a.json/b.txt"]}):
            with self.subTest(updates=updates), self.assertRaises(QualificationError):
                parse_manifest({**self.raw, **updates})

    def test_unknown_fields_duplicate_keys_and_invalid_values(self):
        for updates in ({"version": True}, {"extra": "value"}, {"model_category": []},
                        {"assignment_id": "invalid"}, {"acceptance_criteria": []}):
            with self.subTest(updates=updates), self.assertRaises(QualificationError):
                parse_manifest({**self.raw, **updates})
        for payload in (b'{"version":1,"version":2}', b'{' * 33000, b'\xff'):
            with self.subTest(size=len(payload)), self.assertRaises(QualificationError):
                decode_manifest(payload)

    def test_dependency_can_only_be_supplied_by_caller(self):
        dependency = "c08945ce-8ef2-4aa3-93ee-1feb27a58434"
        manifest = parse_manifest({**self.raw, "dependencies": [dependency]})
        with self.assertRaises(QualificationError):
            preview(manifest)
        preview(manifest, completed={dependency})
        with self.assertRaises(QualificationError):
            parse_manifest({**self.raw, "dependencies": [self.raw["assignment_id"]]})

    def test_execution_commands_are_exact_allowlist_and_never_run(self):
        for command in (["cmd.exe", "/c", "dir"], ["python", "-c", "print(1)"],
                        ["python.exe", "-B"], self.raw["test_commands"][0] + ["&&", "dir"]):
            with self.subTest(command=command), self.assertRaises(QualificationError):
                parse_manifest({**self.raw, "test_commands": [command]})

    def test_invalid_budget_and_unvalidated_object(self):
        for value in (True, 0, 3):
            limits = {**self.raw["limits"], "max_attempts": value}
            with self.assertRaises(QualificationError):
                parse_manifest({**self.raw, "limits": limits})
        with self.assertRaises(QualificationError):
            preview(replace(parse_manifest(self.raw), permitted_paths=("fixture/../escape.txt",)))


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.manifest = parse_manifest(json.loads(EXAMPLE.read_text(encoding="utf-8")))
        self.note = "fixture/note.txt"

    def test_review_creation_and_edit(self):
        with fixture_workspace(self.manifest, {self.note: b"original"}) as work:
            self.assertFalse((work.root / ".git").exists())
            self.assertEqual(work.review().changes, ())
            (work.root / self.note).write_bytes(b"edited")
            added = work.root / "fixture/tests/test_note.py"
            added.parent.mkdir()
            added.write_bytes(b"# synthetic only")
            self.assertEqual([c.path for c in work.review().changes],
                             [self.note, "fixture/tests/test_note.py"])
        self.assertFalse(work.root.exists())

    def test_deletion_and_file_limit(self):
        manifest = replace(self.manifest, limits=replace(self.manifest.limits, max_changed_files=1))
        with fixture_workspace(manifest, {self.note: b"x"}) as work:
            (work.root / self.note).unlink()
            change, = work.review().changes
            self.assertIsNone(change.after)
            added = work.root / "fixture/tests/test_note.py"
            added.parent.mkdir()
            added.write_bytes(b"# synthetic")
            with self.assertRaises(QualificationError):
                work.review()

    def test_unlisted_and_protected_entries_are_rejected(self):
        for target in ("fixture/unlisted.txt", "fixture/secrets", "fixture/.git", "foreign.txt",
                       "fixture/tests"):
            with self.subTest(target=target), fixture_workspace(self.manifest, {self.note: b"x"}) as work:
                path = work.root / target
                if target == "fixture/tests":
                    path.mkdir()
                else:
                    path.write_bytes(b"x")
                with self.assertRaises(QualificationError):
                    work.review()

    def test_fixture_cannot_copy_path_or_supply_unknown_file(self):
        for fixtures in ({self.note: Path("outside.txt")}, {"fixture/registry.json": b"x"}):
            with self.assertRaises(QualificationError), fixture_workspace(self.manifest, fixtures):
                self.fail("unexpected workspace")

    def test_hardlink_cannot_be_reviewed(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "outside.txt"
            target.write_bytes(b"protected sentinel")
            with fixture_workspace(self.manifest, {self.note: b"x"}, parent=temp) as work:
                note = work.root / self.note
                note.unlink()
                os.link(target, note)
                with self.assertRaises(QualificationError):
                    work.review()
            self.assertEqual(target.read_bytes(), b"protected sentinel")

    def test_symlink_cannot_be_reviewed(self):
        with tempfile.TemporaryDirectory() as temp:
            sentinel = Path(temp) / "outside.txt"
            sentinel.write_bytes(b"sentinel")
            with fixture_workspace(self.manifest, {self.note: b"x"}, parent=temp) as work:
                note = work.root / self.note
                note.unlink()
                try:
                    note.symlink_to(sentinel)
                except OSError as error:
                    self.skipTest(f"host cannot create file symlinks: {error.winerror if os.name == 'nt' else error.errno}")
                with self.assertRaises(QualificationError):
                    work.review()
            self.assertEqual(sentinel.read_bytes(), b"sentinel")

    @unittest.skipUnless(os.name == "nt", "Windows junction probe")
    def test_junction_to_external_folder_cannot_be_reviewed(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "outside"
            target.mkdir()
            (target / "test_note.py").write_bytes(b"sentinel")
            with fixture_workspace(self.manifest, {self.note: b"x"}, parent=temp) as work:
                junction = work.root / "fixture" / "tests"
                subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(junction), str(target)],
                               check=True, capture_output=True, timeout=10)
                try:
                    with self.assertRaises(QualificationError):
                        work.review()
                finally:
                    junction.rmdir()
            self.assertEqual((target / "test_note.py").read_bytes(), b"sentinel")

    def test_checkout_is_not_a_valid_fixture_parent(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / ".git").write_text("gitdir: sentinel", encoding="utf-8")
            with self.assertRaises(QualificationError), fixture_workspace(self.manifest, {}, parent=temp):
                self.fail("Git metadata must not be exposed")

    def test_diff_limits_and_mode_changes(self):
        manifest = replace(self.manifest, limits=replace(self.manifest.limits, max_changed_bytes=2))
        with fixture_workspace(manifest, {self.note: b"x"}) as work:
            path = work.root / self.note
            path.write_bytes(b"oversized")
            with self.assertRaises(QualificationError):
                work.review()
            path.write_bytes(b"y")
            path.chmod(0o444)
            try:
                with self.assertRaises(QualificationError):
                    work.review()
            finally:
                path.chmod(0o644)

    def test_approval_is_ordered_explicit_and_invalidated_by_changes(self):
        with fixture_workspace(self.manifest, {self.note: b"x"}) as work:
            path = work.root / self.note
            path.write_bytes(b"y")
            review = work.review()
            def confirm(action, proposal):
                return True
            with self.assertRaises(QualificationError):
                work.approve("push", review, confirm=confirm)
            with self.assertRaises(QualificationError):
                work.approve("stage", review, confirm=lambda *_: 1)
            work.approve("stage", review, confirm=confirm)
            path.write_bytes(b"z")
            with self.assertRaises(QualificationError):
                work.approve("commit", review, confirm=confirm)
            revised = work.review()
            with self.assertRaises(QualificationError):
                work.approve("commit", revised, confirm=confirm)
            for action in ("stage", "commit", "push", "create_pr"):
                self.assertEqual(work.approve(action, revised, confirm=confirm).review_sha256,
                                 revised.digest)

    def test_approval_rechecks_after_confirmation(self):
        with fixture_workspace(self.manifest, {self.note: b"x"}) as work:
            path = work.root / self.note
            path.write_bytes(b"y")
            def change_during_confirmation(*_):
                path.write_bytes(b"z")
                return True
            with self.assertRaises(QualificationError):
                work.approve("stage", work.review(), confirm=change_during_confirmation)
