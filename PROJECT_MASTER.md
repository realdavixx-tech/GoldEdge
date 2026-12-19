# GoldEdge 2.0 — Project mandate and roadmap

**Objective.** Discover robust, sustainable automated trading edges, first demonstrating economic viability under realistic execution and then assessing FTMO suitability. A single instrument/strategy or a portfolio may qualify. No instrument, strategy, profitable edge, challenge purchase or trading deployment is approved.

## Operating principles

- Scientific evidence, simplicity and reproducibility before infrastructure.
- One active checkout at `C:\GoldEdge`, one Python environment and one authoritative private research registry, `local/registry.sqlite3`.
- XAUUSD, EURUSD, US500 and US100 remain initial candidates; other instruments only where data rights, coverage and economics justify them. The earlier gold-first choice was a data-suitability decision, not a trading edge.
- Existing frozen experiments, failed results and restrictions survive the reset. [Research protocol](docs/RESEARCH.md) remains binding: 2015–2021 discovery, 2022–2023 chronological walk-forward, 2024–2026 sealed final evaluation, 2027 onward reserve/prospective. The final holdout is not to be recycled.
- No new engines, dashboards, controllers or tooling without a demonstrated research requirement. No routine autonomous agents.

## Ordered roadmap

| Stage | Required output or gate |
|---|---|
| 0 — Reset | Reconcile unique local reports, registries, commits and data paths. Retire obsolete components after dependency and provenance review. Verify isolated regression tests and live registry routing. Close with a single working checkout and current instructions. |
| 1 — Data and costs | Inventory available discovery data and qualify relevant clocks, sessions and quote paths. Reconcile broker terms and conservative execution-cost assumptions; specify uncertainty. No indiscriminate data acquisition. |
| 2 — Behavior | Observe conditional returns, volatility, momentum, reversal, breakouts and session effects with causal clocks and complete trial accounting. Focus on mechanisms with plausible economics and eligible data. |
| 3 — Edge discovery | Prespecify predictions, baselines, costs, selection budget, power and decision rules. Quantify effect size, uncertainty, multiple testing and stability. No optimization of unsupported mechanisms. |
| 4 — Candidate construction | Convert credible observations into simple executable rules. Reuse existing OHLC screening for eligible exploratory questions and tick-level replay when intrabar or execution details matter. |
| 5 — Validation | Freeze candidate and pipeline before chronological walk-forward and one approved final evaluation. Stress costs, tail risk, risk sizing and FTMO path constraints; reject fragile candidates. |
| 6 — Demo and automation | Only after credible validation, reconcile forward demo performance, independent risk controls, execution and failure handling. Capital or trading requires separate authorization. |

Stage 0 reconciliation is closed. BOOK-010 EURUSD exploratory fixed-bracket screening completed with 21 negative configurations; see [outcome](docs/research/BOOK-010_BRACKET_OUTCOME.md). The active assignment is documentation and pre-run planning for the [five original M5 XAUUSD / US100 baselines](docs/research/FTMO_M5_BASELINES.md). Preserve their original rules and separately identify comparator and book-inspired variants. Begin standalone designs 1 and 2; prioritize the directional-pressure comparison in 3 and the second-attempt comparison in 4 when testing book contributions. The user objective is at least one valid portfolio trade per trading day on average, positive stressed economics and sustainable $100,000 FTMO 2-Step Standard evaluation/funded performance. No historical outcome run, acquisition, account simulation, sealed access or order is released by this handoff. Each later stage requires a specific, justified assignment. A reset is not permission to change frozen research protocols, remove negative evidence, or reopen failed holdouts.

## Retention and authority

Keep original market data, unique research evidence, frozen plans, books and methodology. Retire controllers, superseded implementations, redundant documentation and stale instructions where safe. Historical source revisions remain retrievable by commit; don't duplicate them in active working copies. Keep raw data and private credentials out of Git.

[PROJECT_STATUS.md](PROJECT_STATUS.md) records current state; [docs/NEXT_SESSION.md](docs/NEXT_SESSION.md) lists next actions; [AGENTS.md](AGENTS.md) defines operations. For evidence, consult [MASTER_KNOWLEDGE.md](MASTER_KNOWLEDGE.md), [RESEARCH_INDEX.md](RESEARCH_INDEX.md), and the underlying reports. The pre-reset mandate and decisions are preserved [here](https://github.com/realdavixx-tech/GoldEdge/blob/fe06136092943d50398c48cf6e96aac956e2acc4/PROJECT_MASTER.md).
