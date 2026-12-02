# Retail replay foundation · implementation in progress

Source specification: [five retail strategies](FTMO_FIVE_STRATEGIES.md), PR #95.
This engineering change adds quote-state and execution primitives for the
first two intraday implementations (US100 close and XAUUSD quote recovery).
It is not a strategy registration or a market backtest.

- The new bracket replay uses the existing reference Order/Replay pricing,
  optional exact cached pricing, absolute time exits, delayed liquidation-side
  stops/targets and conservative target caps. Existing closed experiment
  implementations are unchanged.
- The gold formation accumulator and close-demand signal implement the
  proposed decision-level geometry and stress-cost screen on supplied inputs.
  Sizing is a fixed cash risk helper, not a margin or account-risk engine.
- All new tests use invented quotes. A successful synthetic test does not
  qualify the new strategy, confirm performance improvements, or establish
  profitability.

Next local work: verify and bind private manifests, freeze each experimental
variant and its comparisons before return access, qualify the exact US100
cash-session/prior-close/20-session range inputs, reconcile gold signal
frequency without return access, add the calendar/news and account-mark
integration, independent arms (stops may close at different times), native
index tied-timestamp handling, and bounded checkpointed archive replay.
The stopped/risk-sized variants in PR #95 and the time-only variants in PR #94
share a family and must be counted. Run reference/cached equivalence and local
regressions before any eligible 2015–2021 replay. Do not select variants by
outcomes or reopen HYP-002/HYP-004. Gold trend needs separate full-hold,
financing and reset qualification; earnings and auction need their external
point-in-time inputs. Keep reserved partitions sealed. No market data or
live orders in CI.
