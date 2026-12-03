"""Explicit operator-authorized BOOK-010 discovery execution.

Only the frozen 2015–2021 EURUSD exploratory family may run. No orders,
broker connections, new acquisitions or reserved partitions.
"""
from argparse import ArgumentParser
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from datetime import datetime, timezone

from . import ledger
from .price_action_baseline import EXPECTED_FINGERPRINT
from .price_action_discovery import (
    _batch_replay, encode, variants, write_new,
)
from .price_action_discovery_data import (
    INVENTORY_SHA256, QA_SHA256, verify_inventory, weekdays,
)

PLAN_ID = "BOOK-010-EURUSD-EXP-001"
APPROVAL = "APPROVE-BOOK-010-EURUSD-EXP-001"
REGISTRY_BEFORE = "4af60feb9801cf4afecf4edbe62af63f143d6ac8af0be35b6c3b3f5c931135f3"


def plan():
    return {
        "id": PLAN_ID,
        "kind": "exploratory_discovery",
        "question": "Can DD/FB continuation proxies earn cost-adjusted positive expectancy in the available London morning EURUSD session?",
        "inputs": "EURUSD only; 2015-2021 discovery weekdays; fixed verified inventory; no reserved access",
        "method": "Independent DD and FB; fourteen frozen configurations; one lot fixed exposure; observed-complete days and separately retained incomplete outcomes",
        "decision_rule": "Descriptive triage only; no promotion or formal inference. Common complete days of primary/conservative/stress; >=90% total and >=70% each annual coverage, >=100 primary trades on >=50 days, >=$5 mean net/trade, positive absolute net and excess vs matched long, >=4 positive years, positive conservative and stress net. Insufficient coverage/sample is inconclusive.",
        "inventory_sha256": INVENTORY_SHA256,
        "qa_sha256": QA_SHA256,
        "baseline_sha256": EXPECTED_FINGERPRINT,
        "matrix": json.loads(encode([asdict(v) for v in variants()])),
        "trial_budget": 14,
        "calendar_weekdays": 1827,
        "clock": "Europe/London: load [06:55,09:35), entry decisions [08:30,09:25), clock exit 09:30 plus latency",
        "cost_basis": "Dukascopy observed bid/ask; FTMO public 2025-09-29 announced $2.50/lot/side (0.25 pip); assumption only, account-specific commission, latency and slippage not measured. Operator acceptance required. No extra spread charge; no swaps for completed intraday exposure.",
        "cost_source": "https://ftmo.com/de/blog/trading-updates/trading-update-25-september-2025-2/",
        "all_in_gate": "Frozen source spread <=1 pip and projected structural risk <=10 pips; no separately calibrated all-in gate",
        "news_policy": "No news exclusion; no news calendar or FTMO eligibility claim",
        "limit_policy": "One-pipette trade-through at target; target-first synthetic ordering with competing exit recorded, venue fill probability unverified",
        "entry_policy": "Later raw event after entry latency; 5000ms service window; observe invalidation without automatic cancellation",
        "gap_policy": "Raw gap strictly greater than configured threshold resets chart, censors pending entries/positions; do not infer missing fills",
        "risk": "1 standard lot = 100000 EUR, USD10/pip; common nominal emergency distance 10 pips, losses can exceed USD100 plus costs; not equal realized risk",
        "daily_accounting": "Keep all weekdays, null incomplete daily P&L, preserve known trades, compare only common complete days for triage; no future day selection before replay",
        "controls": "Flat; ex-post matched long and reversed direction at strategy fill intervals and same quantity/market cost model, descriptive only; target limit vs market fill asymmetry disclosed",
        "inference": "No confirmatory p-values, selection, optimization, FTMO pass probability or deployment. Future confirmation requires independent frozen family, risk-matched placebo, Holm and block inference.",
        "workers": 16,
        "registry_sha256_before": REGISTRY_BEFORE,
        "reserved_validation_allowed": False,
        "live_execution_allowed": False,
    }


def plan_hash(spec):
    return sha256(encode(spec).encode("utf-8")).hexdigest()


def git(root, *args):
    return subprocess.check_output(
        ["git", "-C", str(root), *args], text=True,
        encoding="utf-8"
    ).strip()


def preflight(root, commit, approved_plan, approval):
    if approval != APPROVAL:
        raise ValueError("Explicit operator approval required")
    spec = plan()
    if approved_plan != plan_hash(spec):
        raise ValueError("Approved plan fingerprint mismatch")
    root = Path(root).resolve(strict=True)
    if root != ledger.ROOT.resolve(strict=True):
        raise ValueError("Use the existing project checkout")
    if git(root, "branch", "--show-current") != "main":
        raise ValueError("Run only from integrated main")
    head = git(root, "rev-parse", "HEAD")
    if head != commit or head != git(root, "rev-parse", "origin/main"):
        raise ValueError("Approved revision must equal local and fetched origin/main")
    if git(root, "status", "--porcelain"):
        raise ValueError("Working tree not clean")
    db = root/"local"/"registry.sqlite3"
    if ledger.DB != db or not db.is_file() or db.resolve(strict=True) != db:
        raise ValueError("Expected central private registry; no override")
    for suffix in ("-wal", "-shm", "-journal"):
        if Path(str(db)+suffix).exists():
            raise ValueError("Registry may have an active writer")
    if sha256(db.read_bytes()).hexdigest() != REGISTRY_BEFORE:
        raise ValueError("Registry fingerprint changed; reconcile first")
    return root, db, spec, head, ledger.code_hash()


def verify_outputs(output, summary):
    days = [d.isoformat() for d in weekdays()]
    entries = summary["day_files"]
    if [d for d, _ in entries] != days:
        raise ValueError("Incomplete or unordered day evidence")
    expected_names = {d+".json" for d in days} | {"summary.json"}
    if {p.name for p in output.iterdir()} != expected_names:
        raise ValueError("Unexpected output files")
    for day, expected in entries:
        path = output/(day+".json")
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("Daily evidence hash mismatch")
    path = output/"summary.json"
    payload = path.read_bytes()
    if payload != encode(summary).encode("utf-8"):
        raise ValueError("Summary evidence mismatch")
    return sha256(payload).hexdigest()


def execute(root, commit, approved_plan, approval):
    root, db, spec, head, code = preflight(root, commit, approved_plan, approval)
    local = root/"local"
    if local.resolve(strict=True) != local:
        raise ValueError("Redirected local workspace")
    lock = local/"book010-discovery.lock"
    with lock.open("x", encoding="utf-8") as f:
        f.write(encode({"plan": PLAN_ID, "commit": head,
                        "started": datetime.now(timezone.utc).isoformat()}))
        f.flush()
        os.fsync(f.fileno())
    # No automatic reuse of an unfinished attempt or failed output directory.
    attempt = None
    output = None
    try:
        # Recheck under the dedicated operator lock before touching the registry.
        if sha256(db.read_bytes()).hexdigest() != REGISTRY_BEFORE:
            raise ValueError("Registry changed after preflight")
        base = local/"research"/"BOOK-010"
        if base.resolve(strict=True) != base or not base.is_dir():
            raise ValueError("Unexpected BOOK-010 evidence path")
        ledger.register(spec, db=db)
        attempt = ledger.start(PLAN_ID, {
            "approved_plan_sha256": approved_plan,
            "git_commit": head, "approved_code_sha256": code,
            "input_sha256": INVENTORY_SHA256,
            "qa_sha256": QA_SHA256,
            "operator_approval": approval,
        }, db=db, once=True)
        output = base/("discovery-"+attempt)
        output.mkdir(exist_ok=False)
        print("Attempt:", attempt, flush=True)
        print("Verifying exact discovery manifest", flush=True)
        entries = verify_inventory(root)
        print("Replaying fourteen exploratory configurations", flush=True)
        summary = _batch_replay(root, output, entries, workers=spec["workers"])
        report_sha = verify_outputs(output, summary)
        if ledger.code_hash() != code or git(root, "rev-parse", "HEAD") != head:
            raise ValueError("Code changed during attempt")
        evidence = {
            "output": output.relative_to(root).as_posix(),
            "summary_sha256": report_sha,
            "plan_sha256": approved_plan,
            "input_sha256": INVENTORY_SHA256,
            "days": len(summary["day_files"]),
            "variants": spec["trial_budget"],
            "descriptive_triage": json.loads(encode(summary["descriptive_triage"])),
            "promotion_allowed": False,
        }
        ledger.finish(attempt, "completed", evidence, db=db)
    except BaseException as exc:
        # Preserve partial files; never retry the registered plan silently.
        if attempt is not None:
            ledger.finish(attempt, "error", {
                "error_type": type(exc).__name__,
                "output": output.relative_to(root).as_posix() if output else None,
                "plan_sha256": approved_plan,
                "retry_allowed": False,
            }, db=db)
        raise
    finally:
        lock.unlink()
    print("Summary:", output/"summary.json")
    print("Summary SHA256:", report_sha)
    print(json.dumps(evidence["descriptive_triage"], indent=2))
    print("COMPLETED EXPLORATORY ONLY; no validation or trading approved")
    return evidence


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--show-plan", action="store_true")
    parser.add_argument("--commit")
    parser.add_argument("--plan-sha256")
    parser.add_argument("--approve")
    args = parser.parse_args()
    if args.show_plan:
        if any((args.commit, args.plan_sha256, args.approve)):
            parser.error("--show-plan does not execute")
        spec = plan()
        print(json.dumps(spec, indent=2))
        print("Plan SHA256:", plan_hash(spec))
        print("No historical reads or registry writes")
        return
    if not all((args.commit, args.plan_sha256, args.approve)):
        parser.error("Use --show-plan, or exact approved commit, plan hash and approval")
    execute(ledger.ROOT, args.commit, args.plan_sha256, args.approve)


if __name__ == "__main__":
    main()
