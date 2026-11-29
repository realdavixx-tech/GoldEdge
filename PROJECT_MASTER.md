# Project GoldEdge

**Mandate.** Independently discover robust, sustainable automated trading edges suitable for FTMO. The eligible unit can be a single instrument/strategy or a portfolio. The project name is historical. The first candidate universe is XAUUSD, EURUSD, US500 and US100.

**Current decision.** XAUUSD is the V1 primary research instrument based on data suitability (GOLD-001); no trading edge established. Discovery archive complete, DATA-QA-001 technical integrity passed, limited descriptive use only, BEHAV-001 completed; BT-001 A–D implemented and flat integration passed per operator. Trading suitability remains inconclusive. See **docs/PHASE_0_RESULTS.md** for actual measurements and the decision, and **docs/MARKET_SELECTION.md** for methodology. Phase 1 provides the offline research environment. No capital is committed.

| Phase | Evidence needed to progress |
|---|---|
| 0. Market selection research | Verify feeds, compare costs against volatility on common dates, audit quote freshness and broker terms. Freeze the selection procedure before validation |
| 1. Infrastructure | Runnable environment, durable registry, repeatable synthetic checks, source register and frozen data boundaries |
| 2. Data qualification | Primary research feed, UTC clocks and venue mappings reconciled; representative coverage and gap audits; immutable dataset manifest; account-specific cost specification or explicit scenario bounds |
| 3. Discovery | Logged descriptive work on 2015–2021 only; one mechanism with a falsifiable prediction, baseline, economic hurdle and specified risk budget |
| 4. Validation | Frozen expanding walk-forward pipeline and one untouched 2024–2026 evaluation; reproducible net performance and uncertainty after selection adjustment |
| 5. Risk and forward demo | Pathwise breach analysis, two-phase targets and constraints, adverse fills and measured forward execution with an untouched demo test |
| 6. Automation decision | Reconcile demo orders and risk events against the simulator; specify failure handling, exposure limits and independent stop control before considering any capital |

## Decisions in force

- Preserve the project's previously proposed partition years. Use 2015–2021 for discovery, four successive half-year walk-forward tests across 2022–2023, and keep 2024–2026 sealed. Await the end of 2026 before final evaluation. Historical coverage remains to be checked.
- Use USD 2-Step Standard for the initial FTMO profile. USD 100,000 is a convenient unit-test scale. Actual challenge size and acceptable breach probability remain undecided.
- Use the Windows i9 CPU, 32 GB RAM, streamed daily CSVs, SQLite and Python 3.13. No GPU setup is necessary for this phase. Start with the standard library and a pinned Prague zone file. Add version-locked Polars/Parquet and notebooks if the historical pipeline warrants them. Keep durable processing code outside notebooks.
- Use a local Git history for research code. The ZIP includes its portable archive as **source-history.bundle**. An optional **git clone source-history.bundle GoldEdge-source** in a separate directory restores the release history. Git is optional to run the release.
- Dukascopy is the candidate historical source. FTMO Free Trial is the intended execution calibration source. Real development-period bid/ask data has been used for all four instruments. Provider-specific formats, coverage, licensing for any expanded use, and broker terms must be verified at acquisition.
- For routine setup and QA, Sol / Medium is sufficient. Revisit Astra / High at hypothesis preregistration, statistical design review and interpretation of out-of-sample results.

## Continue here

Start with the Windows steps in **README.md**. **docs/NEXT_SESSION.md** is the current handoff; **docs/DATA_AND_EXECUTION.md** covers broker specifications and costs. **docs/RESEARCH.md** governs statistical decisions. **RESEARCH_JOURNAL.md** gives a readable handoff; **experiments/registry.sqlite3** is the authoritative run history. Keep both successful and rejected ideas. A negative result can save a paid evaluation fee.

## Strategic roadmap amendment — 2026-11-29
See docs/STRATEGIC_ROADMAP.md for the V1–V4 scope and research principles; docs/NEXT_SESSION.md for the completed archive checkpoint. The frozen statistical protocol in docs/RESEARCH.md remains in force. See current checkpoint for remaining historical runner gates.

## GoldEdge Knowledge
Read [MASTER_KNOWLEDGE.md](MASTER_KNOWLEDGE.md) and [RESEARCH_INDEX.md](RESEARCH_INDEX.md) at relevant research sessions. External version-controlled evidence memory; no AI trading authority. [Policy](docs/KNOWLEDGE_POLICY.md).
