"""Strict data-only schema for V2.1 engineering qualification."""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from uuid import UUID

from .model_router import CATEGORIES

MAX_MANIFEST = 32_768
MAX_FILES = 64
MAX_FILE = 256 * 1024
COMPONENT = re.compile(r"[a-z0-9][a-z0-9_.-]{0,62}")
WINDOWS_DEVICE = re.compile(r"(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?")
PROTECTED = frozenset({
    "data", "historical", "reserved", "holdout", "archives", "experiments",
    "research", "artifacts", "checkpoints", "credentials", "secrets", "registry",
    "jforex", "reports", "manifests", "frozen", "agents.md",
})
SUFFIXES = (".txt", ".md", ".py", ".json")
TEST_COMMANDS = (("python", "-B", "-m", "unittest", "discover", "-s", "fixture/tests"),)


class QualificationError(ValueError):
    """The request or workspace is outside the qualification contract."""


def relative_parts(path):
    if not isinstance(path, str) or len(path) > 160:
        raise QualificationError("invalid path")
    parts = tuple(path.split("/"))
    if not all(COMPONENT.fullmatch(p) and not p.endswith(".")
               and not WINDOWS_DEVICE.fullmatch(p) for p in parts):
        raise QualificationError("nonportable or unsafe path")
    if parts[0] != "fixture":
        raise QualificationError("workspace paths must be under fixture/")
    return parts


def protected(parts):
    return any(p in PROTECTED or p.split(".")[0] in PROTECTED for p in parts)


def file_parts(path):
    parts = relative_parts(path)
    if len(parts) < 2 or protected(parts) or not path.endswith(SUFFIXES):
        raise QualificationError("protected or unsupported file")
    return parts


def assignment_id(value):
    try:
        identifier = UUID(value)
    except (ValueError, TypeError, AttributeError) as error:
        raise QualificationError("assignment IDs must be canonical UUIDv4 strings") from error
    if str(identifier) != value or identifier.version != 4:
        raise QualificationError("assignment IDs must be canonical UUIDv4 strings")
    return value


def exact_keys(obj, names):
    if type(obj) is not dict or set(obj) != set(names.split()):
        raise QualificationError("unexpected or missing manifest fields")


def bounded_text(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 1500:
        raise QualificationError("invalid engineering text")
    return value


def unique_list(value, parse, maximum=MAX_FILES):
    if type(value) is not list or len(value) > maximum:
        raise QualificationError("invalid manifest list")
    items = tuple(parse(item) for item in value)
    if len(set(items)) != len(items):
        raise QualificationError("duplicate manifest entry")
    return items


def test_command(value):
    if type(value) is not list or tuple(value) not in TEST_COMMANDS:
        raise QualificationError("test command is outside the fixed planning allowlist")
    return tuple(value)


@dataclass(frozen=True)
class Limits:
    timeout_seconds: int
    max_attempts: int
    max_ai_invocations: int
    max_changed_files: int
    max_changed_bytes: int


@dataclass(frozen=True)
class Manifest:
    version: int
    assignment_id: str
    objective: str
    permitted_paths: tuple
    prohibited_paths: tuple
    dependencies: tuple
    acceptance_criteria: tuple
    test_commands: tuple
    model_category: str
    limits: Limits

    @property
    def digest(self):
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()

    def authorize_dependencies(self, completed):
        if not set(self.dependencies).issubset(completed):
            raise QualificationError("unmet assignment dependency")

    def denied(self, path):
        parts = relative_parts(path)
        return protected(parts) or any(
            path == prefix or path.startswith(prefix + "/") for prefix in self.prohibited_paths
        )


def parse_manifest(raw):
    exact_keys(raw, "version assignment_id objective permitted_paths prohibited_paths "
                    "dependencies acceptance_criteria test_commands model_category limits")
    if type(raw["version"]) is not int or raw["version"] != 1:
        raise QualificationError("unsupported schema version")
    identifier = assignment_id(raw["assignment_id"])
    dependencies = unique_list(raw["dependencies"], assignment_id)
    if identifier in dependencies:
        raise QualificationError("self dependency")
    permitted = unique_list(raw["permitted_paths"], lambda p: "/".join(file_parts(p)))
    prohibited = unique_list(raw["prohibited_paths"], lambda p: "/".join(relative_parts(p)))
    criteria = unique_list(raw["acceptance_criteria"], bounded_text, 16)
    commands = unique_list(raw["test_commands"], test_command, 4)
    if not permitted or not criteria or not commands or raw["model_category"] not in CATEGORIES:
        raise QualificationError("assignment requires files, acceptance criteria, tests and a known model category")
    limits = raw["limits"]
    caps = {"timeout_seconds": 600, "max_attempts": 2, "max_ai_invocations": 5,
            "max_changed_files": MAX_FILES, "max_changed_bytes": MAX_FILE}
    exact_keys(limits, " ".join(caps))
    if any(type(limits[k]) is not int or not 1 <= limits[k] <= ceiling
           for k, ceiling in caps.items()):
        raise QualificationError("limits exceed qualification policy")
    manifest = Manifest(1, identifier, bounded_text(raw["objective"]), permitted, prohibited,
                        dependencies, criteria, commands, raw["model_category"], Limits(**limits))
    if any(manifest.denied(path) for path in permitted):
        raise QualificationError("contradictory path policy")
    for path in permitted:
        if any(other.startswith(path + "/") for other in permitted):
            raise QualificationError("permitted files cannot be ancestors of each other")
    return manifest


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise QualificationError("duplicate JSON field")
        result[key] = value
    return result


def decode_manifest(data):
    if not isinstance(data, bytes) or len(data) > MAX_MANIFEST:
        raise QualificationError("manifest exceeds size limit")
    try:
        return parse_manifest(json.loads(data.decode("utf-8"), object_pairs_hook=_unique_pairs))
    except (UnicodeError, RecursionError, json.JSONDecodeError) as error:
        raise QualificationError("invalid manifest JSON") from error
