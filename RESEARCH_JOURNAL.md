# Research journal | 28 November 2026

| ID | Attempt or decision | Evidence and disposition |
|---|---|---|
| ENV | Build a clean CPython 3.13 environment | Host's default venv creation requested unavailable ensurepip. Phase 1 needs zero pip packages. Recreated with --without-pip and tested with CPython 3.13.5 on Linux. Windows script supplied; local PC run pending |
| ENG-001 | Audit invented two-sided ticks | Four quotes, one tied timestamp pair, one gap over 60 seconds. Mean quote-weighted spread USD 0.225 per oz. Fixture behaved as designed |
| ENG-001 | Inject a crossed quote into the same audit path | CLI returned nonzero and recorded the error with the rejected input's checksum. Both successful and failed attempts remain queryable |
| ENG-002 | Reproduce a block-bootstrap calculation | For the deliberately adverse synthetic fixture, seed 271828 produced 770 of 1,000 four-day paths breaching the daily floor. This is an engineering reference value |
| DESIGN | Reconcile engineering draft with the original project discussion | Before any market-data access, restored the proposed 2015–2021 / 2022–2023 / 2024–2026 split. The earlier software checkpoint used different example years. Reran both fixture audits and the risk smoke run. All six attempts retained |
| QA | Regression suite | 13 tests passed. Covers time boundaries, label purging, quote ordering, DST, fills, costs, intraday losses, reproducibility and preservation of failed results |
| DATA-001 | Audit an original XAU/USD tick export for 2019-06-04 UTC | Preregistered. Await the first real export and calendar/units review. There is no market P&L or FTMO pass-rate estimate |

**Next decision.** If the original CSV and calendar review agree, expand the audit to representative sessions, holidays, both DST transitions and periods of stress before selecting a strategy family. If they disagree, retain the error, log a versioned adapter or data-source change, and repeat the pilot.

**Append after each research session.** Record experiment and attempt IDs, predicted versus observed outcome, data and code identity, what failed, what was learned and the next decision. For full attempt records run **python -m goldedge history** inside the configured environment.
