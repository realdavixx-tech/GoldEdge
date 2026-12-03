# GoldEdge status — 2026-12-03

**Current milestone: Stage 1 — BOOK-010 EURUSD qualification and replay preparation.** Stage 0 closure is recorded by approved integration of this checkpoint. No strategy is validated or approved. Historical outcomes, new acquisition, autonomous controllers and live orders remain blocked. See [BOOK-010 Gate 1 evidence](docs/research/BOOK-010_GATE1.md) for merged Gate 0, current dataset fingerprints and operator-reported diagnostics.

## Operator-reported and verified through local script output

- The original remote baseline is preserved at commit `fe06136092943d50398c48cf6e96aac956e2acc4` and the recovery branch `archive/pre-v2-reset-2026-12-03`.
- All GoldEdge-related C: root directories have been consolidated under `C:\GoldEdge`; 15 registered worktrees have been reduced to one. Local main was fast-forwarded to the remote baseline; 23 merged local branches were removed.
- The central private registry `local/registry.sqlite3` contains 31 plans, 71 attempts and 71 results, after comparing 12 distinct database snapshots. Ten result conflicts were resolved in favor of complete acquisition evidence: eight parsed-equivalent JSON records and two with extra missing-interval details. Original databases and recovery artifacts were retained. Operator-reported SHA-256 at merge: `4af60feb9801cf4afecf4edbe62af63f143d6ac8af0be35b6c3b3f5c931135f3`.
- The reset branch changes the ledger default and five explicit per-output registry writers to the central registry, guards the historical tracked snapshot, and isolates smoke/audit and CI/setup tests. Local isolated regression and smoke verification subsequently passed (see below); the historical runner paths were not re-executed.
- The [OHLC screen outcome](docs/research/OHLC_SCREEN_30.md#completed-exploratory-screen--2026-12-03) is now summarized from operator output: 25 completed, five coverage-blocked, no shortlist. Local report and leaderboard were hash-verified against the central registry by the operator. Exact report, leaderboard, input, code and manifest identities are now recorded in the linked outcome (attempt `a08b4d0b-3af5-47a0-96c5-6ad0f7070607`); the separate archived batch (28 completed, two blocked, no advancement) has been recovered and transcribed in [its own record](docs/research/OHLC_SCREEN_30_ARCHIVED_BATCH.md). The operator recomputed report and leaderboard hashes, both matching the archived record, confirmed the adapter commit locally, and verified the central registry hash remained unchanged. No market rerun; the individual archived registry row was not freshly shown in the final check.
- The archived Carver library metadata edit is incorporated. Untracked acquisition utilities (compiled JForex artifacts, configuration, overnight Java collector and preparation script) are preserved in the retired-worktree archive; their unique utility is unverified and they are not adopted. The historical acquisition registry was reconciled into the central database.

- Operator-reported remote cleanup completed: 98 merged branches retired; the initial five remaining actual remote branches were independently confirmed by the GitHub branch listing, then reduced to four by retiring the automation-only branch. The original commits are reachable through main and a verified local bundle. The local synthetic benchmark cleanup subsequently reported completion, central registry unchanged, and clean main.
- One older unmerged branch remains. The automation-only qualification branch was retired by the operator after backup; four actual remote branches remain. PR #94 contains unique research designs; retain until disposition. Its first two mechanisms overlap later negative/discontinued retail investigations; its third is an untested conditional EURUSD price-lattice proposal, not an approved experiment.

## Reset engineering checkpoint

Operator-reported isolated Windows regression on reset commit `17d5fba`: 317 tests in 18.744 seconds, OK, exit 0; returned to main and verified central registry unchanged. This validates only that revision. Operator-reported isolated Windows regression on commit `57fc217`: 304 tests in 16.919 seconds, OK, exit 0; returned to main and verified central registry unchanged. The subsequent operator-reported Windows regression on commit `17d8c9f` passed all 306 tests in 17.689 seconds; synthetic smoke completed and the central registry hash remained unchanged. This establishes synthetic/regression behavior for that revision, not historical replay equivalence.

## Research boundaries

HYP-002 and HYP-004 remain rejected and closed. The retail quote-recovery study had zero viable candidates, and the US100 closing-demand and daily gold EMA explorations failed their priority thresholds. See [retail results](docs/research/RETAIL_EXPLORATORY_RESULTS.md), [data qualification](docs/research/DISCOVERY_DATA_QUALIFICATION.md) and [acquisition runbook](docs/HISTORICAL_ACQUISITION.md). FX and US100 coverage/cost qualification limitations remain; no inference of FTMO readiness. All acquisition/provenance details must be reviewed before resumption.

Discovery is restricted to the frozen period; walk-forward, final lockbox and reserve retain their original protection. No orders or new market outcome runs are authorized by the reset.

GitHub Actions passed for reset commit `537a5f3179724821d0c302fa49b8f9e5a327cef6` (run 47025102941). Subsequent verification bookkeeping is documentation-only; final head CI and explicit merge approval remain the integration gates.

## Historical reset handoff and current next actions

See [docs/NEXT_SESSION.md](docs/NEXT_SESSION.md) for the action list and [PROJECT_MASTER.md](PROJECT_MASTER.md) for the roadmap. The complete historical status, including measured acquisition checkpoints and prior engineering verification, is [preserved at the pre-reset commit](https://github.com/realdavixx-tech/GoldEdge/blob/fe06136092943d50398c48cf6e96aac956e2acc4/PROJECT_STATUS.md). Its old next actions are superseded, not its evidence.
