# Study 011 · Intermarket strategy cards

[Matrix](study-011-intermarket-matrix.md) · [Source and empirical comparison](study-011.md) · [Execution and account fit](study-011-applicability.md)

## Read this distinction before implementing

| Claim | Observable implication and discriminating comparison |
|---|---|
| Contemporaneous correlation | Same-window returns covary. Treat the second instrument as a risk/control variable until it predicts a separate future window. |
| Predictive lead–lag | A fresh completed input adds to a target-only prediction of a later target move after decision lag, joint freshness and spread. Time precedence in one feed cannot distinguish true leadership from a shared shock repriced asynchronously. |
| Temporary dislocation | A specified residual shrinks later. Identify the anchor and counterpart, and require executable prices to support the narrowing. |
| Common-factor exposure | Apparent diversification collapses after aligning USD signs, market beta, currency and clocks. It can change mark-to-market tails without adding prediction. |
| Conditional regime | The relationship is different under an observable prior or current state. Compare at matching opportunity count and exposure to distinguish filtering from prediction. |
| Causal mechanism | Identification requires something like an observed surprise, time change, timed orders, or exogenous shock and plausible alternative controls. An assigned participant narrative is insufficient. |
| Historical coincidence | An ex-post co-move, peak or selected event sequence is a case description. The real-time event, admissible opportunity set and alternative calendar still need definition. |

### Shared operations

Use midprices only for features. For instrument `i`, at known cutoff `c`, form `r_i(a,c)=ln(mid_i(c)/mid_i(a))` using the latest valid quote at/before each cutoff, after validating quote age at both boundaries. Reject or separately account for missing times and stale marks, including eligible inactive opportunities. Use observable publication and availability time to delay the decision. Define an entry only on a fresh executable target quote strictly after signal and no earlier than the modeled delay. Define an exit at its frozen time or risk event on the executable side. Buy at ask, sell at bid. Record entry/exit slippage and costs according to the existing model, without charging bid/ask twice. Trading on one instrument can use several observing instruments without pretending the exposure is hedged.

Hypothetical calculations below are deliberately small and use invented observations. They illustrate sign, causal boundaries and costs. Window lengths, coefficient fit, risk budget, threshold, scope and permissible orders are left to separate approved design. Temporal conversions resolve Europe/London, America/New_York, Asia/Tokyo, broker business day and Prague midnight individually.

<a id="ge-s011-01"></a>
### GE-S011-01 · Gold and FX information transfer

**Original.** Ch. 1 pp. 6–15, figs. 1.3, 1.4 and 1.10. Gold generally moves opposite USDX and with EUR, with a notable 2005 exception. Ch. 4 pp. 90–94 contrasts tightening and euro weighting. The book provides neither leadership nor an intraday lag estimate.

**Currency-denomination control.** The book prices gold across currencies (pp. 8–15). At common midpoints, gold in EUR is XAUUSD divided by EURUSD, and gold in JPY is XAUUSD multiplied by USDJPY. Their log changes are the gold return minus the EURUSD return and the gold return plus the USDJPY return, respectively. These arithmetic combinations share inputs with the original signals. Treat them as exposure attribution and cross-clock checks.

**Adaptation.** International investors, dealers and macro traders can reprice currency exposure before their gold positions fully adjust. A broader USD move with EURUSD up, GBPUSD up and USDJPY down motivates a later rise in XAUUSD if target price has not repriced. Use peers as controls when jointly available. A EUR-only rise may be ECB news, and a USD decline driven by a change in real yield creates a shared cause. Price changes do not identify actors or make a currency move exogenous. A cross-price lag can persist only if subsequent gold response survives the observed first adjustment and costs. Distinct from a broad gold–USD exposure: prediction targets later gold change conditional on its own earlier change. Observe a completed common block and score after realistic delay into a separate same-session block. No overnight is assumed in the adaptation.

```text
gold, euro = fresh_past_returns(window, cutoff)
base = earlier_fit(own_gold, clock, spread_state, volatility)
augmented = earlier_fit(base_inputs, euro, available_leave_target_out_usd_controls)
if fresh_and_eligible and incremental_score_passes_frozen_rule:
    request_one_XAUUSD_leg_after_cutoff_plus_delay
    exit_on_fixed_eligible_clock_or_account_guard
```

**Example.** EURUSD +8 bp, GBPUSD +6 bp, USDJPY −7 bp are sign-consistent with USD weakness. If the preceding gold move is +1 bp, a later gold response remains possible. An illustrative one-unit purchase at 2,000.20 and exit bid at 2,000.35 earns 0.15 before fees and slippage. A 0.20 combined fee/adverse amount makes the net −0.05. Each change could reflect an immediate common release. **Baseline/fail:** own gold plus clock, then broad USD as a matched input. Drop EURUSD if it adds no after-delay prediction or only repeats its USD component. Firewalls are synchronized clocks, quote-age controls, delayed placebos and independent period blocks. [Execution](study-011-applicability.md#causal-alignment-and-costs)

<a id="ge-s011-02"></a>
### GE-S011-02 · London USD peer handoff

**Original boundary.** Ch. 3 pp. 51–57 and Ch. 4 pp. 94, 108–110 motivate differing currency responses and overlapping USD exposure. The existing [London handoff memo](../research/EURUSD_LONDON_HANDOFF_FEASIBILITY.md) supplies the actual timestamps and prediction. It is an existing E0 proposal, with frozen separate data timing gates.

**Adaptation.** Dealer/customer activity changes with the trading session. If incoming information reprices GBPUSD and USDJPY first, their agreement can predict the later EURUSD change. Normalize USD signs before combining. For positive USD strength use `−r_EURUSD, −r_GBPUSD, +r_USDJPY`. EURUSD itself cannot enter a peer-only USD index used to prove an independent increment. Better predictability from peer prices after local time controls is possible even if participants are unknown. An executable one-leg target keeps EUR and USD exposure. Clock-time FX drift, Asian/European news, JPY rate shocks, relative quote ages and shared flows can explain it.

```text
gbp, jpy, eur = fresh_returns_on_existing_observation_window()
usd_peers = (-gbp, +jpy)
if contemporaneous_peer_signs_agree and existing_clock_is_eligible:
    proposed_eur_direction = -sign(usd_peers[0])
    compare_with_own_EURUSD_and_time_of_day_at_same_opportunities()
    score_single_leg_quote_side_entry_and_existing_exit_only_if_authorized()
```

**Example.** GBPUSD −4 bp and USDJPY +3 bp imply two positive USD readings. Direction in EURUSD is short; simultaneous EURUSD −9 bp suggests the target may already contain the common information. Compare conditional forecast and delayed executable return, with the original same-clock own move and constant session direction. Fail if timing gates fail, own price absorbs the result, admissible quote age eliminates it, the lead swaps on direction-inverted windows, or plausible latency/commissions erase it. No clock or parameter change is part of Study 011.

<a id="ge-s011-03"></a>
### GE-S011-03 · Equity selloff to yen funding unwind

**Original.** Ch. 5 pp. 121–125, figs. 5.6–5.9, discusses late U.S. equity weakness and yen follow-through between U.S. close and Tokyo, with further stress proxies and COT on pp. 129–136. The cited 25–30 S&P points and ~1.5–1.8% are narrative examples, with no unbiased rule threshold. Treat local clock and historical labels as illustrative, with DST-aware mapping for a new design.

**Adaptation.** Global leveraged portfolios selling risky assets and covering yen funding can create later JPY demand. If the mechanism survives a completed broad late equity selloff, predict USDJPY down after a causal observation and entry. US100 is a tech-heavy replacement for S&P/Dow evidence. Technology-specific repricing, simultaneous USD funding demand, a U.S. rates shock, spot yen-specific news and either asset’s delayed quotes can generate the same pattern or the opposite response. Compare broad-market confirmation where readily available. Own-yen weakness or strength and general USD peers are controls or distinct directions for comparison. Research at the closest existing common window can study association. It cannot answer the post-close question if the endpoint is outside available FX data.

```text
equity_shock = completed_US_equity_return(before_cash_cutoff)
risk_state = past_only_breadth_or_named_synchronized_context()
yen_already = completed_USDJPY_return(before_cash_cutoff)
if broad_selloff_in_predeclared_state and fresh_yen_entry_window:
    predict_negative_later_USDJPY()
    compare_own_yen_plus_clock_and_USD_state()
    score_one_USDJPY_leg_to_predeclared_exit_or_guard()
```

**Example.** US100 falls 80 bp in an invented late block and US500 falls 60 bp while USDJPY is near unchanged. Broad risk stress is more plausible than if US500 were flat, but a subsequent short filled at 149.98 and closed at ask 149.95 earns 0.03 JPY per base USD before fees. At 1,000 base USD that is JPY 30, about USD 0.20 near 150 JPY per dollar. Gap stress and dated conversions dominate small returns. If USDJPY already gapped −50 bp before the entry, the drop does not belong to strategy P&L. **Fail:** no later move versus own yen trend at the same clock, broad-sign instability, or gains confined to infeasible liquidity/news/reset times. [Readiness](study-011-applicability.md#instrument-readiness)

<a id="ge-s011-04"></a>
### GE-S011-04 · Gold versus equity conditional refuge

Ch. 1 pp. 16–21 and equity/gold ratios describe historical relative performance, including episodes where gold and stocks both advanced. Investors may move defensively into bullion, or sell it to meet margin calls. Faster risk-off demand can be observed through equities but direct real yields, risk funding and hedging need other series. Define one observed equity shock and prior state. Add a predeclared USD proxy and own gold return, test whether later gold returns are positive in a compatible state. Relative gold rise during equity decline can coexist with both falling in USD. Use same-day late exits and conditional eligible moves if quoted. Costs peak in stress. Simple baseline uses gold trend and volatility at matched exposure. Failure under changes of denominator, constant USD effects or adverse-excursion floors downgrades the claim to a risk label. Use the book's equity/gold ratio as `r_ratio = r_equity − r_gold` only after agreeing units and clocks, without assigning a stable anchor. See [daily evidence](study-011.md#independent-evidence).

<a id="ge-s011-05"></a>
### GE-S011-05 · Relative policy-path repricing

**Original and adaptation.** Ch. 4 pp. 90–106 discusses changing Fed and ECB rates. Chs. 6 and 9 analyze yield curves with selected macro turning points. A new experiment would focus on a dated change in a **matched-horizon expected short-rate differential**. FX investors and macro desks react to changes in the future path, with a possible residual adjustment after rates move. Real-rate and FX channels both matter for gold. A rate rise driven by future growth, distress, inflation or central-bank information can change the equity and commodity sign. A secondary one-leg US100 question is whether a separately observed tightening shock predicts later index weakness beyond the index first response. Two aligned FX moves are useful USD controls but cannot identify this policy shock by themselves. Yields are not causally exogenous just because their timestamp is earlier. Require authorized maturity-matched yield/futures/OIS and timestamped release or statement data. Convert signed futures price changes to implied rates under the contract’s quotation convention and isolate target, path and broad risk. Enter a one-leg USD FX expression after legal and executable delay and hold to a prespecified release-relative close. Spreads, missed quotes and correlated tail risk are highest near releases.

```text
path_change = delta(implied_US_rate_at_H - implied_foreign_rate_at_H)
path_innovation = remove_current_target_component_using_prior_fit(path_change)
forecast_later_USD_move(path_innovation, own_initial_FX_move, event_type)
```

**Example.** If the matched U.S. path rises 12 bp and the foreign path rises 3 bp, the differential shifts +9 bp. That suggests USD strength under a pure relative tightening interpretation, with no trade if pricing is already complete at legal entry. **Baseline/fail:** compare the direction of actual target-rate surprise and same-clock initial FX change. Fail if differential explains only the initial jump or path result is dominated by one release family. The data are worth seeking only if an identifiable after-entry question survives feasibility of event clocks and funded conditions.

<a id="ge-s011-06"></a>
### GE-S011-06 · Delayed reaction to economic surprises

**Original boundary.** Chs. 4 and 6 discuss historical releases and policy reactions. [LIT-002](../research/lit-002/README.md) provides the existing GoldEdge announcement evidence. Define surprise with timestamped first release minus pre-release survey, and optionally scale by volatility estimated from earlier comparable releases. Monetary repricing can move USD and gold rapidly. Slower end-user reallocation might leave later price response but benchmark immediate repricing and later continuation as distinct windows. Eligible input includes component releases and minutes of true availability, with no revisions. Trade one target after the regulatory and quote window allows, with fixed exit and maximum adverse mark-to-market handling. Price-only event moves can be used as predictors for a different question about price response, without identifying fundamental surprise. Small candidate counts, same-minute releases, liquidity vacuum and populated slippage are reasons to abandon even a statistically favorable conditional mean. Fail if no net increment over signed surprise or own first response, or if funded entry is unavailable.

<a id="ge-s011-07"></a>
### GE-S011-07 · Benchmark-fix inventory reversal

**Independent, already indexed.** Krohn, Mueller & Whelan links intraday reversals to institutional fixing clocks. Laïdi discusses flow and hedging context but gives no benchmark-fixing trading rule. Dealers serving fixing-linked customer orders manage inventory and hedge before and after the benchmark. A recognized reference clock can concentrate predictable demand. The paper observes USD strength into fixes and reversal afterward. It also documents substantial cost heterogeneity between liquidity provider and demander. Price-only adaptation tests a clock-linked average reversal and possible conditional increment from pre-fix USD peer move, on one FX leg. Use official historical local benchmark schedules, policy change dates, days with actual fixing, eligibility and fees. Main documented FX exports cover London morning. Do not equate opening and fixing clocks or infer other sessions from bulk completion.

```text
fix = historically_effective_benchmark_time(trading_date)
pre = causal_signed_usd_pressure_before(fix)
candidate = later_fx_reversal_if_clock_and_flow_agree(pre)
compare_fixed_post_clock_direction_and_time_shifted_placebos(candidate)
score_after_quote_side_crossing_at_eligible_times()
```

**Example.** A +5 bp USD move before a hypothetical fix followed by −2 bp midpoint retracement is only indicative. If two half-spreads plus delay and fees sum to 3 bp, the net is −1 bp. **Fail:** no edge over ordinary session drift, only provider fills, timing determined by in-sample choices, or batch coverage misses the historical fix’s effective clock. Tail risk comes from news, end-month position changes and short-lived liquidity. [Prior record](../research/lit-002/empirical.md#s05)

<a id="ge-s011-08"></a>
### GE-S011-08 · Month-end equity hedge rebalancing

**Independent derivation.** Book Ch. 7 p. 172 onward separates portfolio flows from FX reserve composition. Hau–Rey and Melvin–Prins supply the relevant hedge logic and empirical conditioning. A foreign asset portfolio appreciation increases foreign-currency exposure relative to its prior fixed hedge, so a fund targeting a constant hedge ratio may sell additional foreign currency forward. Relatively strong home equity can thereby predict weaker home currency against the benchmark before month-end fixing. Direction follows precisely which currency the portfolios sell. Exposure, hedge ratio, netting and domestic-vs-foreign own returns matter. Require appropriate foreign and home equity total-return proxies, available dates and FX for the corresponding fix. A US100 month-to-date return alone provides no identified differential. Treat the fixing as an event with information formed before the target session and one eligible FX leg. Compare generic month-end USD drift, lagged FX, and non-month-end controls. Reject if calendar pressure accounts for the result or if few active events and pre-fix spreads erase expected net gain. No institution-specific holdings are implied from tape inference.

<a id="ge-s011-09"></a>
### GE-S011-09 · Technology residual continuation or convergence

Ch. 1 equity/gold and Ch. 6 divergences motivate comparing separate prices. The book supplies no US100–US500 strategy. Estimate on preceding data `e_t=r_US100,t−beta*r_US500,t` at a defined common clock. A short-lived mechanical flow shock predicts later opposite-signed residual move, while durable tech-sector revaluation predicts persistence. Test the chosen sign given a separately justified cause. Selecting it after observing returns converts two distinct predictions into a search. One leg tests the target’s net return with an informative peer and retains broad equity beta. A two-leg position tests a residual and pays both directions on both legs. Tradeable legs need quantity scaling by point value, price (if target coefficients refer to percentage returns), FX, lot rounding and broker order chronology. At an illustrative 1.2 hedge coefficient, US100 +18 bp and US500 +10 bp imply a +6 bp residual. Zero net edge after leg costs ends the economic case. Baselines are one-leg own return and fixed beta. Fail if the sign depends on stale US500 quotes, changing beta, a few sector news events, or common market moves. US500 remains sample-only in the evidence reviewed.

<a id="ge-s011-10"></a>
### GE-S011-10 · Curve inversion or steepening as background state

Ch. 6 pp. 138–153 and Ch. 9 pp. 225–230. Use `s_t=y_10Y,t−y_2Y,t`. A decline could come from an increase in short rates or a decline in long rates. Distinguish changes in both components, expected policy and term premium rather than signing a slope move as economic stress. The source’s inversions and peaks use selected multi-month cycles and retrospectively labeled turning points. Institutional expectations and bank credit conditions could drive a slow regime. Authorized point-in-time rates and vintage macro observations can compare a slow state against current-rate level and other inputs. No immediate entry/exit follows from the case studies. Test a future state interaction, or defer. Fail if a future-dated peak or long-run average creates the result, or if state adds no incremental forecast at the target horizon.

<a id="ge-s011-11"></a>
### GE-S011-11 · Commodity terms-of-trade flow

Chs. 2, 4 and 8, especially Ch. 4 pp. 102–110 and Ch. 8 pp. 207–208. Commodity demand or supply can change the value of exporter receipts, expected monetary response and hedging flows, e.g. oil and CAD. Persistent commodity appreciation may strengthen CAD, but simultaneous broad USD moves or a domestic rate shift can dominate. One-leg FX input would use causal oil returns, front-roll adjustment and aligned comparison rates with delayed entry/exit and fees. Daily oil evidence limits transfer to shorter windows, and the original CAD/AUD examples are outside the current panel. Test a signed commodity increment against common USD and native FX baselines only if the question warrants obtainable coverage and costs. Fail under changed production/import exposure, measurement with contemporaneously unavailable oil data, or lack of net incremental prediction.

<a id="ge-s011-12"></a>
### GE-S011-12 · Gold/oil shock divergence

Ch. 6 pp. 153–159, Fig. 6.9 and Ch. 9 Fig. 9.10. Dividing USD gold per ounce by USD oil per barrel gives a relative level in barrels per ounce. Its log change is `r_gold−r_oil`. For an oil-supply shock a declining ratio can indicate oil-specific tightening, inflation pressure and slower growth. A gold sell-off gives the same sign with a different story. A GoldEdge test would require raw dated oil, roll events, aligned gold and possibly a dated shock series. Compare the ratio as a regime variable with the separate numerator and denominator and rates or USD. Treat selected recession episodes as illustrative. No direct entry, reliable threshold, exit or implementation edge from the ratio. Reject if an inferred supply shock is only a risk or dollar co-move. No additional collection justified here.

<a id="ge-s011-13"></a>
### GE-S011-13 · Position crowding amplifies reversal

Ch. 1 pp. 21–22 and Ch. 5 pp. 129–133 discuss shifts in speculative futures commitments. Institutional leverage puts a time-varying potential inventory behind a later unwind. Store position report observation and **release** times separately. Use normalized net position in its historical category as a slow state, together with a fresh adverse price shock. A successful adaptation predicts a larger later opposite move to the crowded direction relative to a time- and risk-matched plain contrarian signal. Recurring trends can stay crowded, and aggregate futures positions do not measure broker or cash carry inventories. The alternative explanation is prior trend strength. Fast trades need eligible bid/ask and clock despite weekly source input. Use as a risk control unless incremental direction and costs are demonstrated.

<a id="ge-s011-14"></a>
### GE-S011-14 · Credit stress confirmation

Ch. 5 pp. 132–136, Fig. 5.15. Credit spreads can distinguish systemic risk from an isolated corporate selloff. Intermediary risk and changes in financing capacity may preserve stress over an intraday FX window. A fresh spread increase could strengthen the predicted yen response to equity weakness if USD funding flows do not dominate. Cash high-yield indices and intraday traded instrument prices may have different availability, component liquidity and exposure to the equity/rate move. Keep stale close measurements as lagged states. An identified promise is lower account loss clustering or improved later response versus equity and FX-only state. Defer absent timely rights and timestamps. Do not infer this state from the target’s later price.

<a id="ge-s011-15"></a>
### GE-S011-15 · Structural portfolio and reserve flows

Chs. 3 and 7, especially pp. 172–189, and Ch. 9 pp. 230–236. Different investor groups respond to growth, asset prices, reserve rules and fiscal conditions. Quantity changes, valuation from FX moves and revisions can point in different directions. Slow flow and reserve publications offer context on which currency regime might persist. They contain no executable signal, exit or reliable lag for the proposed horizon. For a separate event question require actual first publication timestamps, current expectations, valuation adjustment and economically relevant clocks. Benchmark a historical mean or plain FX exposure. Falsify if sign is explained by exchange-rate revaluation or structural data are reported after the hypothesized trade. Keep as an explanatory channel for the independently timed hedge and policy cards.

[Source distinction and methodology](study-011.md) · [Astra mechanism pool](study-011-astra-handoff.md)
