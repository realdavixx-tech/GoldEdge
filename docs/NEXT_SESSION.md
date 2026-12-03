# GoldEdge — next actions

Current phase: **BOOK-010 EURUSD exploratory discovery preparation**. Stage 0 reconciliation is closed by the merged PR #103; PR #104 integrated the immutable discovery loader and replay accounting. Historical outcomes remain unreleased until the exact operator-approved invocation.

1. Review and integrate the [discovery release proposal](research/BOOK-010_DISCOVERY_RELEASE.md) after green CI and explicit merge approval. The existing synthetic benchmark is sufficient; do not repeat data QA or add unrelated infrastructure.
2. Synchronize clean main in the one checkout. Verify no protected process or registry writer is active. Display the exact plan with `python -m goldedge.price_action_release --show-plan`. Approve the exact commit, plan hash, provisional costs and scope before running the one-shot release. Do not start automatically on merge.
3. Execute only the 14 prespecified exploratory comparisons on the fixed 2015–2021 EURUSD inventory. Retain all outcomes, missing/incomplete days and artifacts; do not repeat an attempt after a failure without reconciliation and a new approved plan. The runner compares raw/chart/context counts with earlier outcome-free QA diagnostics and records completed/error evidence in the central private registry.
4. Review the summary and descriptive triage. No parameter tuning, reserved partition, new acquisition, funded-account or trading release. Confirmatory inference requires a new frozen study and the original [research protocol](RESEARCH.md).

No Codex, autonomous controller, order or further acquisition is authorized. No promotion or FTMO readiness claim. Source fidelity, independent review and account-specific execution costs remain outstanding.

Use [PROJECT_STATUS.md](../PROJECT_STATUS.md) and [PROJECT_MASTER.md](../PROJECT_MASTER.md) for the roadmap. Preserve all prior evidence and failed experiments; do not restart completed research.
