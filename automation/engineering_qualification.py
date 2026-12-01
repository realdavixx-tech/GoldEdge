"""Offline V2.1 previews, synthetic workspace review, and approval receipts."""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import stat
import sys
import tempfile

from .engineering_manifest import (
    MAX_FILE, MAX_FILES, MAX_MANIFEST, QualificationError, decode_manifest,
    file_parts, relative_parts,
)

ACTIONS = ("stage", "commit", "push", "create_pr")
MAX_ENTRIES = 256
REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


def _require_plain(path, *, directory):
    info = path.lstat()
    right_type = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)
    if not right_type or getattr(info, "st_file_attributes", 0) & REPARSE_POINT:
        raise QualificationError("link, reparse point or unsupported filesystem object")
    if not directory and (info.st_nlink != 1 or info.st_size > MAX_FILE):
        raise QualificationError("hard link or oversized file")
    return info


def _check_root(root):
    if not root.is_absolute() or ".." in root.parts or root.anchor.startswith("\\\\"):
        raise QualificationError("workspace must use a local absolute path")
    for path in (*reversed(root.parents), root):
        _require_plain(path, directory=True)
        if (path / ".git").exists() or (path / ".git").is_symlink():
            raise QualificationError("qualification workspace must be outside Git checkouts")


def _ancestors(path):
    parts = relative_parts(path)
    return {"/".join(parts[:index]) for index in range(1, len(parts))}


def preview(manifest, completed=()):
    # Revalidate at the authorization entry point, including objects created by Python callers.
    validated = decode_manifest(json.dumps(asdict(manifest)).encode())
    validated.authorize_dependencies(completed)
    return {"manifest": asdict(validated), "manifest_sha256": validated.digest,
            "writable_roots": ["fixture/"], "worker_execution": "disabled",
            "os_isolation": "unqualified", "approval_required_for": list(ACTIONS)}


@dataclass(frozen=True)
class Entry:
    kind: str
    mode: int
    size: int = 0
    sha256: str = ""


@dataclass(frozen=True)
class Change:
    path: str
    before: Entry | None
    after: Entry | None


@dataclass(frozen=True)
class Review:
    manifest_sha256: str
    changes: tuple

    @property
    def digest(self):
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Approval:
    action: str
    review_sha256: str


def _snapshot(root, manifest):
    _check_root(root)
    result = {}
    pending = [root]
    files = 0
    directories = set().union(*(_ancestors(path) for path in manifest.permitted_paths))
    while pending:
        directory = pending.pop()
        _require_plain(directory, directory=True)
        for child in directory.iterdir():
            if len(result) >= MAX_ENTRIES:
                raise QualificationError("too many workspace entries")
            path = child.relative_to(root).as_posix()
            relative_parts(path)
            if manifest.denied(path):
                raise QualificationError("prohibited workspace path")
            info = child.lstat()
            if stat.S_ISDIR(info.st_mode):
                _require_plain(child, directory=True)
                if path not in directories:
                    raise QualificationError("unexpected workspace directory")
                pending.append(child)
                result[path] = Entry("directory", stat.S_IMODE(info.st_mode))
                continue
            file_parts(path)
            if path not in manifest.permitted_paths:
                raise QualificationError("unapproved workspace file")
            info = _require_plain(child, directory=False)
            if info.st_mode & (stat.S_ISUID | stat.S_ISGID | 0o111):
                raise QualificationError("executable or privileged mode is prohibited")
            files += 1
            if files > MAX_FILES:
                raise QualificationError("too many workspace files")
            with child.open("rb") as handle:
                content = handle.read(MAX_FILE + 1)
            if len(content) != info.st_size:
                raise QualificationError("workspace file changed during review")
            result[path] = Entry("file", stat.S_IMODE(info.st_mode), len(content),
                                 hashlib.sha256(content).hexdigest())
    return result


class _FixtureWorkspace:
    """Trusted-host qualification object. The directory cannot contain live worker processes."""

    def __init__(self, root, manifest):
        self.root = root
        self.manifest = manifest
        self._baseline = _snapshot(root, manifest)
        self._approvals = []

    def review(self):
        current = _snapshot(self.root, self.manifest)
        changes = []
        changed_bytes = 0
        for path in sorted(self._baseline.keys() | current.keys()):
            old, new = self._baseline.get(path), current.get(path)
            if old == new:
                continue
            if (old and old.kind == "directory") or (new and new.kind == "directory"):
                # Authorized containing directories may appear or disappear with their files.
                children = current if new else self._baseline
                if (old and new) or not any(p.startswith(path + "/") and e.kind == "file"
                                            for p, e in children.items()):
                    raise QualificationError("unexpected directory change")
                continue
            if old and new and old.mode != new.mode:
                raise QualificationError("file mode change is prohibited")
            changed_bytes += max(old.size if old else 0, new.size if new else 0)
            changes.append(Change(path, old, new))
        limits = self.manifest.limits
        if changed_bytes > limits.max_changed_bytes or len(changes) > limits.max_changed_files:
            raise QualificationError("diff exceeds assignment limits")
        return Review(self.manifest.digest, tuple(changes))

    def approve(self, action, review, *, confirm):
        """Generate an offline receipt after a trusted operator confirms this action.

        Receipts are in-memory evidence only. They cannot invoke Git or publish.
        """
        current = self.review()
        if not current.changes or current != review:
            raise QualificationError("approval requires a current, nonempty diff")
        if self._approvals and self._approvals[-1].review_sha256 != current.digest:
            self._approvals.clear()
        if len(self._approvals) >= len(ACTIONS) or action != ACTIONS[len(self._approvals)]:
            raise QualificationError("action approval is out of sequence")
        if confirm(action, current) is not True:
            raise QualificationError("operator declined action")
        if self.review() != current:
            raise QualificationError("workspace changed during approval")
        receipt = Approval(action, current.digest)
        self._approvals.append(receipt)
        return receipt


@contextmanager
def fixture_workspace(manifest, fixtures, *, completed=(), parent=None):
    """Materialize explicitly supplied synthetic bytes, with no repo or environment copy."""
    preview(manifest, completed)
    if type(fixtures) is not dict or len(fixtures) > MAX_FILES:
        raise QualificationError("invalid fixtures")
    for path, content in fixtures.items():
        file_parts(path)
        if path not in manifest.permitted_paths or type(content) is not bytes or len(content) > MAX_FILE:
            raise QualificationError("invalid fixture content or target")
    parent = Path(parent if parent is not None else tempfile.gettempdir())
    _check_root(parent)
    with tempfile.TemporaryDirectory(prefix="goldedge-v21-", dir=parent) as temp:
        root = Path(temp)
        for path, content in fixtures.items():
            dest = root.joinpath(*file_parts(path))
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as handle:
                handle.write(content)
        yield _FixtureWorkspace(root, manifest)


def main():
    if len(sys.argv) != 2 or sys.argv[1] != "preview":
        print("Usage: python -m automation.engineering_qualification preview < manifest.json",
              file=sys.stderr)
        return 2
    try:
        manifest = decode_manifest(sys.stdin.buffer.read(MAX_MANIFEST + 1))
        print(json.dumps(preview(manifest), indent=2))
    except (QualificationError, OSError):
        print("Engineering manifest or authorization rejected.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
