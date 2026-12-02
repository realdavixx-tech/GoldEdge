"""Local discovery-only runner for the two frozen retail exploratory studies."""
import argparse
import csv
import json
from pathlib import Path
import time

from . import ledger
from .continuous_full import digest, write_json

INITIAL = 100_000.


def performance(trades, equity):
    """Annual equity changes use the last observed mark carried from the prior year."""
    wins = sum(r["net_usd"] for r in trades if r["net_usd"] > 0)
    losses = -sum(r["net_usd"] for r in trades if r["net_usd"] < 0)
    peak = INITIAL
    drawdown = 0.
    year_end = {}
    for day, value in equity:
        peak = max(peak, value)
        drawdown = max(drawdown, peak - value)
        year_end[day[:4]] = value
    previous = INITIAL
    annual = {}
    for year, value in year_end.items():
        annual[year] = {
            "net_usd": value - previous,
            "closed_trades": sum(r["exit_day"].startswith(year) for r in trades),
        }
        previous = value
    return {"closed_trades": len(trades), "net_usd": previous - INITIAL,
            "closed_trade_net_usd": wins - losses,
            "return_pct": (previous / INITIAL - 1) * 100,
            "profit_factor": wins / losses if losses else None,
            "drawdown_usd": drawdown, "annual": annual}


def csv_output(path, rows):
    fields = dict.fromkeys(key for row in rows for key in row)
    with path.open("x", encoding="utf-8", newline="") as stream:
        if fields:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)


def run(study, archive, qualification, output):
    if study == "us100":
        from .retail_us100_exploratory import analyze
        slug = "retail-us100-exploratory-001"
    else:
        from .retail_gold_trend_exploratory import analyze
        slug = "retail-gold-trend-exploratory-001"
    plan_path = ledger.ROOT / "experiments" / f"{slug}.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    output.mkdir(parents=True, exist_ok=False)
    registry = output / "registry.sqlite3"
    fingerprint = {"plan_sha256": digest(plan_path), "code_sha256": ledger.code_hash()}
    ledger.register(plan, registry)
    attempt = ledger.start(plan["id"], fingerprint, registry)
    started = time.monotonic()
    try:
        detail, days, trades, paths = analyze(archive, qualification)
        curves = [{"day": day, "series": label, "equity_usd": value}
                  for label, values in paths.items() for day, value in values]
        artifacts = {}
        for name, rows in (("days", days), ("trades", trades), ("equity", curves)):
            path = output / f"{name}.csv"
            csv_output(path, rows)
            artifacts[name] = digest(path)
        metrics = {label: performance([r for r in trades if r["series"] == label], values)
                   for label, values in paths.items()}
        require_unchanged = all((digest(plan_path) == fingerprint["plan_sha256"],
                                 ledger.code_hash() == fingerprint["code_sha256"]))
        if not require_unchanged:
            raise ValueError("Frozen plan or code changed during replay")
        report = {"id": plan["id"], "attempt": attempt, **fingerprint, **detail,
                  "trials": plan["trials"], "metrics": metrics, "csv_sha256": artifacts,
                  "elapsed_seconds": time.monotonic() - started}
        path = output / "report.json"
        write_json(path, report)
        ledger.finish(attempt, "completed", {"report_sha256": digest(path)}, registry)
    except Exception as exc:
        ledger.finish(attempt, "error", {"error": str(exc)}, registry)
        raise
    print(json.dumps(report, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=("us100", "gold"))
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--qualification-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--confirm-authorized", action="store_true", required=True)
    args = parser.parse_args()
    run(args.study, args.archive_root.resolve(), args.qualification_root.resolve(),
        args.output.resolve())


if __name__ == "__main__":
    main()
