"""Offline verification and coverage report for embedded JForex exports."""
import argparse
import hashlib
import json
from pathlib import Path

from .expanded import calendar, load_plan, qualify
from .ledger import ROOT

CACHE = ROOT / "local" / "jforex-bulk"


def verify(folder, plan):
    present = 0
    for row in calendar(plan):
        path = folder / row["file"]
        checksum = path.with_suffix(".sha256")
        if not path.exists() and not checksum.exists():
            continue
        if not path.is_file() or not checksum.is_file():
            raise ValueError(f"Incomplete archive: {row['file']}")
        with path.open("rb") as handle:
            actual = hashlib.file_digest(handle, "sha256").hexdigest()
        if actual != checksum.read_text(encoding="ascii").strip():
            raise ValueError(f"Checksum mismatch: {row['file']}")
        present += 1
    return present


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualify", action="store_true")
    parser.add_argument("--confirm-authorized", action="store_true")
    args = parser.parse_args()
    plan = load_plan()
    present = verify(CACHE, plan)
    print(f"Verified archive files: {present}/448")
    if not args.qualify:
        return
    if not args.confirm_authorized:
        parser.error("Confirm applicable provider permissions first")
    CACHE.mkdir(parents=True, exist_ok=True)
    meta = {"provider": "Dukascopy JForex embedded history",
            "permission_reference": "User attestation, 2026-11-28; not independently verified",
            "export_method": "GoldEdgeBulkCollector embedded IHistory.getTicks",
            "conversion_notes": "UTC ISO timestamps; bid/ask as returned; volume retained",
            "authorized_for_intended_use": True, "timezone": "UTC",
            "symbols": {"XAUUSD":"XAU/USD","EURUSD":"EUR/USD",
                        "US500":"USA500.IDX/USD","US100":"USATECH.IDX/USD"}}
    path = CACHE / "source.json"
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8")) != meta:
            raise ValueError("Conflicting source metadata")
    else:
        with path.open("x", encoding="utf-8") as handle:
            json.dump(meta, handle, indent=2)
    report, manifest = qualify(CACHE, ROOT / "local" / "expanded", plan)
    print(json.dumps({"status": report["status"], "coverage": report["coverage"],
                      "manifest": str(manifest)}, indent=2))
    if report["status"] != "coverage_gate_pass":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
