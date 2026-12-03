"""Frozen BOOK-010 Gate 0 configuration.

Unimplemented strategy and execution fields remain
reserved specification entries, not active capabilities.
Historical and live execution remain prohibited.
"""
import hashlib
import json
from pathlib import Path
from types import MappingProxyType


BASELINE_PATH = Path(__file__).with_name(
    "book010_gate0.json"
)

EXPECTED_FINGERPRINT = "9c9c1e038f18c0c6bbe633f9848711260bb8410175193ba109595c6a325f557d"


def fingerprint(data):
    payload = json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False
    ).encode("utf-8")

    return hashlib.sha256(payload).hexdigest()


def freeze(value):
    if isinstance(value, dict):
        return MappingProxyType({
            k: freeze(v) for k, v in value.items()
        })

    if isinstance(value, list):
        return tuple(freeze(v) for v in value)

    return value


def validate_baseline(data):
    if fingerprint(data) != EXPECTED_FINGERPRINT:
        raise RuntimeError(
            "BOOK-010 baseline fingerprint mismatch"
        )

    for field in (
        "historical_execution_allowed",
        "reserved_validation_allowed",
        "live_execution_allowed"
    ):
        if data.get(field) is not False:
            raise RuntimeError(
                "Unauthorized execution configuration"
            )

    return freeze(data)


BASELINE = validate_baseline(
    json.loads(
        BASELINE_PATH.read_text(encoding="utf-8-sig")
    )
)

AUTHOR = BASELINE["author_reference"]
CHART = BASELINE["chart_proxy"]
FEATURES = BASELINE["features"]
DD = BASELINE["dd"]
FB = BASELINE["fb"]
RANGE = BASELINE["range"]
MANAGEMENT = BASELINE["management"]
EXEC = BASELINE["execution"]
SYNTHETIC = BASELINE["gate0_synthetic"]
