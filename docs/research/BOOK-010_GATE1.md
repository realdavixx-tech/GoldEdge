# BOOK-010 — Gate 1 evidence and replay preparation

Date: 2026-12-03. Operator-reported local diagnostics; no strategy outcome computed.
Status: data integrity passed; restricted discovery scope proposed; historical execution **blocked**.

## Evidence and identities

- Gate 0 PR #102 merged as cdd2d37f704ba4f70f3d50b11553a64019a10887; CI for 5099aba3024ec22dbecc58bdf89142fedb90048d passed.
- Operator's Gate 1 script required clean main containing that merge and the unchanged registry SHA-256 `4af60feb9801cf4afecf4edbe62af63f143d6ac8af0be35b6c3b3f5c931135f3`; completed successfully. Registry remains unchanged in subsequent outputs.
- Discovery-only daily Parquet root: `local/historical-acquisition/fx-london/parquet/EURUSD`. 1,816 daily files, 29,447,816 in-window ticks, 196.97 MiB. All sidecar hashes and row counts verified; no integrity errors, duplicate excess rows or equal-millisecond events.
- Sorted day|Parquet SHA256|row count inventory SHA-256: `42769da0aa73777e428652563f809b6868a7fdd5df4d2c390347644d6a45dba2`.
- Private QA report `local/research/BOOK-010/BOOK-010_EURUSD_GATE1_QA.json`, SHA-256 `53fc3971cf9feecf0d6324a1f411f01afdf6b500a35fd676c5a795e98893a159`. Earlier local timestamp-only report fingerprint differs from the archived published report, and is stale (1,697 missing/incomplete days). Do not overwrite or pretend that earlier evidence was reconciled. The current independently checked inventory is the input identity for this proposal; source sidecar linkage is retained, original raw-hour rehash not repeated.
- All 11 missing weekdays fall on Christmas or New Year's Day; keep them in the denominator, no unsupported closure assumption. Original three-pair qualification remains inconclusive.
- 53 gaps >60s on 27 days; six gaps >120s on five days. Largest 433,646 ms.
- Quote-weighted spreads: mean 0.2803033 pips, median 0.3, p95 0.5, p99 0.6, maximum 14.5. 99.8787584% <=1 pip; no zero spreads. These are source quotes, not calibrated FTMO fills.

## Chart and clock diagnostics

Existing collection 06:55–09:35 Europe/London. Diagnostic entry window [08:30,09:25), exit proxy first raw quote within 5s after 09:30. Context requires 90 minutes and 7,000 chart events. All weekdays remain visible. Readiness is an availability diagnostic, not a causal strategy selection filter; do not skip a day merely because its later exit quote will be missing.

| Policy | Gap | Events | Complete bars | Context-ready days | Joint-ready days |
|---|---:|---:|---:|---:|---:|
| All updates | 60s | 29447816 | 419754 | 1739 | 1726 |
| All updates | 120s | 29447816 | 419772 | 1740 | 1727 |
| Price changes | 60s | 24830151 | 353801 | 1714 | 1701 |
| Price changes | 120s | 24830147 | 353822 | 1715 | 1702 |

All-updates/60s annual joint readiness: 254/261, 254/261, 252/260, 256/261, 253/261, 258/262, 199/261. 2021 materially weaker; no exclusion. Price-change counts differ by a few events because each reset starts with its first raw quote. The 4,617,669 repeated price observations vary markedly by year (2016 ~39.9%, 2021 ~0.6%); feed-equivalence and original author chart fidelity remain unverified. No future-derived day selection or trading signals computed in QA.

## Proposed experiment design — not released

Question: can the two frozen source-inspired DD and FB families produce positive cost-adjusted expectancy during the available EURUSD morning session? Hypothesized continuation of directional impulse after compressed/straight correction; costs or false breakouts can erase the effect. Each family runs independently, including its named baseline variants, with no competing-family trade suppression. One position at a time per family. No parameter tuning, other instruments or additional strategy implementation.

Primary chart uses all updates; 60s raw quote gap reset is a proposed engineering policy. Price-change sensitivity changes only chart updates, not raw quote execution or gap timing. 120s gap comparison changes only the threshold. No changes to the immutable Gate 0 baseline. Start every day flat, no new submitted entries outside [08:30,09:25), preserve already submitted market orders within the frozen service window, scheduled market exit 09:30 plus exit latency; preserve target-first synthetic ordering and log competing orders. No artificial exit on the final quote, no cross-day carry. Gap-censored positions and terminal exposure are explicitly unknown, not zero P&L. Preserve all 1,827 weekdays, including missing/incomplete days; eligible observed no-trade days are zero, incomplete days are not.

Proposed reference cost inputs (assumptions, not measured execution): EURUSD broker snapshot 2026-11-28: USD account, contract 100,000, pip $10/lot, tick size 0.00001, lot min/step 0.01/max 50, floating spread. Commission provisional 0.25 pips/side pending current account-specific confirmation. No double-counting spread; quoted side execution plus adverse slippage. Reference/conservative/stress market slippage 1/3/5 pipettes; entry and technical exit 100/250/500 ms, emergency 50/100/250 ms. Entry service window proposed 5,000 ms. Target trade-through one pipette remains a synthetic assumption; no venue queue evidence. Size-dependent FTMO pricing unknown. No broker connection or orders.

Proposed exploratory family budget: each DD/FB X02 primary; X00 and X01 controls at reference costs; X02 conservative and stress costs; X02 reference at 120s gap; X02 reference with price-change chart at 60s. Fourteen comparisons total, declared before outcomes; retain all, no threshold search, no promotion or formal inference from this exploratory screen. Before outcome release, freeze fixed-size USD exposure/risk, matched exposure/placebo and flat controls, all-in cost and gap policies, daily ledger/incomplete-day handling, economic hurdle, trial accounting and reporting. Follow frozen research protocol; any subsequent confirmatory family requires preregistration, block inference and multiplicity correction. No validation partition access.

## Current engineering scope

Implement and test session-scoped replay primitive only: separate DD/FB, raw/chart clocks, scheduled close and terminal/censored accounting. No loader, CLI, historical outcomes or live registry writer in this PR. Still required: manifest-restricted loader and replay parity, durable daily/transaction records, complete marked equity and comparison accounting, frozen plan/cost confirmation, explicit historical execution release. Source fidelity review and independent sign-off remain outstanding. No claim of historical performance, FTMO suitability or deployment.
