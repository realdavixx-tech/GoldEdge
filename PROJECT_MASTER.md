# Project GoldEdge

**Status on 28 November 2026:** Phase 1 research infrastructure released. Market experiments completed: 0. First real-data pilot: registered, pending original export. Active strategies: 0.

**Mandate.** Discover an independent XAU/USD effect, measure it out of sample, and determine whether its risk path fits FTMO. Automation starts with reproducible research. Any order execution is a separate, later decision. Trading capital committed to this project: zero.

| Phase | Evidence needed to progress |
|---|---|
| 1. Infrastructure | Runnable environment, durable registry, repeatable synthetic checks, source register and frozen data boundaries |
| 2. Data qualification | DATA-001 parsed and reconciled; representative coverage and gap audits; immutable dataset manifest; account-specific cost specification or explicit scenario bounds |
| 3. Discovery | Logged descriptive work on 2015–2021 only; one mechanism with a falsifiable prediction, baseline, economic hurdle and specified risk budget |
| 4. Validation | Frozen expanding walk-forward pipeline and one untouched 2024–2026 evaluation; reproducible net performance and uncertainty after selection adjustment |
| 5. Risk and forward demo | Pathwise breach analysis, two-phase targets and constraints, adverse fills and measured forward execution with an untouched demo test |
| 6. Automation decision | Reconcile demo orders and risk events against the simulator; specify failure handling, exposure limits and independent stop control before considering any capital |

## Decisions in force

- Preserve the project's previously proposed partition years. Use 2015–2021 for discovery, four successive half-year walk-forward tests across 2022–2023, and keep 2024–2026 sealed. Await the end of 2026 before final evaluation. Historical coverage remains to be checked.
- Use USD 2-Step Standard for the initial FTMO profile. USD 100,000 is a convenient unit-test scale. Actual challenge size and acceptable breach probability remain undecided.
- Use the Windows i9 CPU, 32 GB RAM, streamed daily CSVs, SQLite and Python 3.13. No GPU setup is necessary for this phase. Start with the standard library and a pinned Prague zone file. Add version-locked Polars/Parquet and notebooks if the historical pipeline warrants them. Keep durable processing code outside notebooks.
- Use a local Git history for research code. The ZIP includes its portable archive as **source-history.bundle**. An optional **git clone source-history.bundle GoldEdge-source** in a separate directory restores both engineering checkpoints. Git is optional to run the release.
- Dukascopy is the candidate historical source. FTMO Free Trial is the intended execution calibration source. Structural checks have run on synthetic quotes only. Provider-specific formats, coverage, licensing for any expanded use, and broker terms must be verified at acquisition.
- For routine setup and QA, Sol / Medium is sufficient. Revisit Astra / High at hypothesis preregistration, statistical design review and interpretation of out-of-sample results.

## Continue here

Start with the Windows steps in **README.md**. **docs/DATA_AND_EXECUTION.md** contains the DATA-001 export and audit instructions. **docs/RESEARCH.md** governs statistical decisions. **RESEARCH_JOURNAL.md** gives a readable handoff; **experiments/registry.sqlite3** is the authoritative run history. Keep both successful and rejected ideas. A negative result can save a paid evaluation fee.
