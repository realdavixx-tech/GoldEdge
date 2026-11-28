# GoldEdge research protocol v2 | frozen 2026-11-28

## What constitutes an edge?

A candidate needs a positive expected net payoff at a specified size and clock, sufficient independent observations, and a survivable equity path under the chosen account rules. A rising underlying price can make a long-only backtest look skilled. Compare with a long-exposure benchmark matched by session, holding time and risk, plus a flat benchmark. For direction signals also shuffle directions within comparable sessions or use a prespecified placebo. Apply the same quote-side costs to active benchmarks.

## Data partitions fixed before inspecting market outcomes

All intervals use UTC and exclude their ending boundary. Coverage is a hypothesis to verify in Phase 2.

| Partition | Calendar period | Permitted use |
|---|---|---|
| Discovery | 2015–2021 | QA, economic mechanism, descriptive exploration, fit and candidate construction |
| Walk-forward | Jan–Jun and Jul–Dec of 2022 and 2023 | Four chronological half-year tests. Train from Jan 2015 to the start of each test. Freeze the recipe before the first result |
| Final lockbox | Jan 2024–Dec 2026 | One evaluation of one frozen research pipeline, with a dated decision recorded beforehand |
| Reserve | Jan 2027 onward | Reserved for future research. Distinguish historical reserve from truly prospective data observed after strategy freeze |

Each fold may refit using earlier data by the frozen rule. Choose parameters using time-ordered inner splits *within training*. Changing a rule after viewing outer outcomes consumes those years for that idea. Label that change exploratory and find fresh confirmation. If coverage fails, document the defect and freeze a new design before viewing performance. Separate the final holdout physically and restrict the strategy loader to explicit manifests. Phase 0 research loaders restrict all pilot and sample dates to the discovery partition. There is no general-purpose historical strategy loader in this release.

## From observation to a falsifiable experiment

1. On discovery data only, characterize spread, update cadence, missingness, volatility, and sessions. Record each exploratory cut and every signal family inspected. Quote update frequency measures activity on one feed.
2. Identify one observed regularity and a credible reason a trader could earn compensation after paying the spread. Write the predicted direction, expiry horizon and a condition that would disprove it. For example, a narrower spread in a session predicts lower entry costs; it does not, by itself, predict which way the market will move.
3. Freeze features, label end times, entries/exits, order sizes, planned variants, abstention conditions, null, primary statistic, block lengths, cost stresses and decision thresholds. Count discarded notebooks and manual variants in the search budget. Record every market, signal and parameter trial in the confirmatory family. The initial cost comparison has six pairs. For the first edge study freeze one primary strategy specification and at most two prespecified parameter variants across the eligible instrument universe. A wider search requires a newly logged family.
4. Freeze the assessment before joining outcomes. Use past-only rolling features and as-of joins on actual publication times. A bar [t,t+Δ) becomes available at t+Δ plus measured processing delay. Fit scaling, percentiles, imputation and model selection on training data. Record signal time, earliest usable time, order time and fill time. No backward fills, revised releases, full-sample z-scores or same-bar close fills.
5. Purge training samples whose labels or positions reach the test start. Add the prespecified embargo for uncertainty in observation/label times. Warm rolling features from observable history. Start each fold flat or replay a frozen, documented carry-in state. Keep labels and trades wholly inside their scored fold; handle end-of-fold liquidation with executable quotes. Test that appending future quotes cannot alter earlier decisions, orders or fills.
6. Pool disjoint walk-forward result paths once and retain per-fold and stress-regime results, including no-trade days. Report gross/net USD P&L, net USD per trade, daily return on initial capital, turnover, exposure, drawdown, tails, trade/day counts and dependence. Report whether removing the single best day or fold reverses the conclusion.

## Inference and promotion

Primary endpoint for the first directional study is mean net daily USD P&L above the prespecified exposure-matched baseline at common fixed risk. Report absolute net P&L as well. Define a minimum economically useful effect and size before the experiment. Use paired strategy-minus-benchmark daily observations. Count eligible no-trade days as zero strategy P&L. Estimate uncertainty with contiguous trading-day blocks. Prespecify five trading days as the primary block and repeat at 2, 10 and 20 days; revisit before freezing if discovery autocorrelation suggests longer dependence.

For the predeclared family test one-sided hypotheses and use Holm adjustment at familywise 5%. Generate null p-values from a centered, block-resampled series at the specified null mean. Use enough replicates to resolve the familywise threshold. Report a matching lower confidence bound, trial count and choices. For one finalist, require a positive lower bound above the economic hurdle, positive absolute net walk-forward P&L, and positive net expectancy under the preregistered cost stress. Fail or label inconclusive when the evidence fails these criteria or when too few independent blocks support inference. Do not stop early on significance. Log methodological details and rejection rationale. The statistical tests and strategy runner are future deliverables.

After the full 2026 calendar year closes and before opening the 2024–2026 lockbox, freeze and hash code, data manifests, fitted/refit recipe, risk sizing, thresholds, exact score and decision. Use it once. A disappointing result stays in the registry. No tweaking against this year. Passing earns an independent forward demo test under observed FTMO costs and account rules. Specify sample size, duration, acceptable breach upper bound, and stopping logic in advance based on the target use. Follow-up validation must cover adverse conditions. No capital, paid challenge or orders are part of Phase 1.

## Path risk and Monte Carlo

The implemented bootstrap replays contiguous blocks of complete, fixed-USD-exposure days flat at both Prague midnights. Each input day needs net closing change and worst *intraday marked equity* relative to opening balance, including fees. The day trough includes the opening and closing values. On the first violating day it counts each touched-below floor and stops the path. Counts can overlap. An exact floor contact is tracked separately in a full event ledger if needed. This sampler estimates whether a path breaches within a specified horizon. It has no profit-target stopping rule.

For strategy evaluation, build daily summaries from complete chronological quote-level replay and retain inactive eligible days. Compare multiple block lengths, slippage and news/gap scenarios. Use a fixed seed and at least 10,000 paths per preregistered scenario, and report Monte Carlo error (for example a Wilson interval for a simulated breach fraction). Finite historical sample uncertainty, alternative regimes and cost-model errors require separate sensitivity checks; more draws cannot fix them.

A pass-probability engine must track the order of mark-to-market losses and flat-account target achievement, trading-day counts, and transition to a fresh Verification account. Report pass, breach and unresolved by a *research* horizon, plus time to outcome. Position sizing based on current equity, or positions carried over a reset, require full event replay on every simulated path. Do not apply the fixed-size day-summary sampler to those situations. The tolerable breach rate is a research decision to settle before strategy selection.

Further reading on selection bias is in [Bailey and López de Prado](https://ssrn.com/abstract=2460551).

The Phase 0 market-selection rule, family scope, and portfolio constraints are specified in **docs/MARKET_SELECTION.md**.
