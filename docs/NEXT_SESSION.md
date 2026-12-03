# GoldEdge — next actions

Current phase: **frequency-first BOOK-010 exploration**. Stage 0 reconciliation is closed. BOOK-010-EURUSD-EXP-001 completed: DD one trade, FB zero, both insufficient evidence. The operator verified every daily artifact. Preserve the private registry and original experiment; do not rerun or overwrite V1. See [frequency screen and evidence](research/BOOK-010_FREQUENCY_V2.md).

1. Review and integrate the small frequency-screen PR after green CI and user merge approval. No additional execution-engine development or new data acquisition before the signal count.
2. Run BOOK-010-FREQ-002 once from clean synchronized main, with the exact existing 2015–2021 EURUSD manifest, via `python -m goldedge.price_action_frequency --run`. No P&L or fills. Retain the output and registry record. No competing registry writers.
3. Review DD, FB and SB opportunity rates, annual results and deduplicated portfolio frequency. User target: at least one valid trade per trading day on average, preferably 1–3. The five-minute clustered signal rate is a proxy only, not realized trading frequency. Report inactive days and both ready-day and calendar-day denominators.
4. If frequency is insufficient, deprioritize these interpretations and screen the remaining source-inspired range/block-break families with minimal causal implementations. If frequency is sufficient, separately freeze and authorize a costed exploratory backtest using existing execution infrastructure. Do not select or loosen parameters based on profitability, and do not claim an edge from signal counts.

No Codex, autonomous controller, reserved dataset access, order, funded account or further acquisition authorized. Confirmatory research retains the original [frozen protocol](RESEARCH.md). No trading strategy validated.

Use [PROJECT_STATUS.md](../PROJECT_STATUS.md) and [PROJECT_MASTER.md](../PROJECT_MASTER.md) for the roadmap. Preserve all prior evidence and failed experiments.
