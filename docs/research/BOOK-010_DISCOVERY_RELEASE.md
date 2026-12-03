# BOOK-010 — EURUSD exploratory release proposal

Date: 2026-12-03. PR #104 integrated at 29f362409c4262c563ae642240375d5ea1ea6c1f; its final CI run 47151848859 passed Ubuntu and Windows after using spawn for replay workers. Operator-reported benchmark evidence is in [the runner checkpoint](BOOK-010_DISCOVERY_RUNNER.md). The present release proposal must pass its own CI and review.

## Scope and fixed decision

Plan ID BOOK-010-EURUSD-EXP-001, newly registered exploratory family (not the first confirmatory edge study). Exact plan and matrix are emitted by the release module. Fourteen configurations from [Gate 1](BOOK-010_GATE1.md), no search or early stopping, 16 workers, 1,827 calendar weekdays (including 11 absent dates), EURUSD only, discovery 2015–2021 only. One standard lot is fixed nominal exposure, not a recommended live position size or equal realized risk.

The purpose is cheap negative screening before allocating further research. Descriptive triage of each family's primary, conservative and stress arms on their common observed-complete days requires:

- >=90% of all weekdays on common support and >=70% in each individual year.
- >=100 closed primary trades across >=50 active days; these are practical screening thresholds, not a power calculation.
- >=USD 5 net per primary trade (0.5 pips per standard lot), positive net and positive net excess over interval/quantity-matched long exposure.
- >=4 positive primary years, and positive absolute net under both conservative and stress costs.

Report every variant and every year regardless of status. If coverage or sample is inadequate label insufficient evidence; otherwise any failed triage threshold means no priority. Passing means interesting for follow-up only, not confirmation or promotion. Fixed/initial structural, gap and chart sensitivities remain descriptive. Do not select a winning arm by its maximum P&L. Common support may depend on unresolved exposure; the conditional comparison is explicitly descriptive, not unbiased full-period profitability. Complete path and matched-risk inference are not established. No parameter tuning, reserved partition, funded-account or trading release.

The 0.25-pip-per-side commission scenario corresponds to the public [FTMO announcement of 25 September 2025](https://ftmo.com/de/blog/trading-updates/trading-update-25-september-2025-2/), not confirmed account-specific charges. Operator must accept its provisional use for this exploratory study. Limit execution, slippage, latency, news and feed fidelity remain model assumptions. The exploratory run does not require opening an account or placing orders. No claim of FTMO suitability.

## Operator-controlled release

After approved merge and green CI, with no protected processes or other registry writers active, synchronize the single clean main checkout. Display the exact plan without reading historical data or writing the registry:

```powershell
Set-Location C:\GoldEdge
git switch main
git pull --ff-only origin main
.\.venv\Scripts\python.exe -m goldedge.price_action_release --show-plan
```

Review the plan, commit, matrix and assumptions before separately authorizing execution. The invocation requires the exact merged commit and displayed plan SHA-256, plus the literal approval token APPROVE-BOOK-010-EURUSD-EXP-001. This is explicit operator approval of the model assumptions and historical replay, not trading. Do not automatically execute after merging.

The release checks clean synchronized main, project root, central registry fingerprint, and no SQLite WAL/journal artifacts; the dedicated lock protects against duplicate release invocations, not unrelated writers. Register the immutable plan and start one attempt before verifying the inventory and replaying. Report progress by day and store ordered evidence with exclusive creation. Verify every daily file hash and the summary before recording completion. On failure retain output and register the error; a hard interruption can leave an unfinished attempt or lock for manual recovery. Never delete or bypass them to retry silently. Preserve the private registry and reports locally.

Output: `local/research/BOOK-010/discovery-<attempt>/summary.json` plus 1,827 per-day JSON evidence files. Record summary hash and descriptive triage in the central registry. No external market API or broker session.

The immutable Gate 0 config remains synthetic-only; the new distinct release module is the only approved entry point for this proposed family after explicit operator authorization. Its older unreleased runner entry point still rejects execution. Source fidelity, independent sign-off and calibrated FTMO costs remain necessary before any candidate advances. No historical outcomes examined as of this proposal.
