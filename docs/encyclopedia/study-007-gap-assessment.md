# Study 007 — GoldEdge V4 execution-cost gap assessment

## Scope and status

This independently developed assessment applies Kissell’s 2014 TCA framework to the current GoldEdge design. It does not modify COST-001, frozen plans, cost assumptions or the V4 engine. Current FTMO terms and current instrument specifications were not verified.

Read-only sources: [transaction-cost model](../research/TRANSACTION_COST_MODEL.md), [V4 architecture](../research/PERFORMANCE_ENGINE_V4.md), [COST-001](../research/COST_001.md), [calibration design](../research/COST_001_FTMO_CALIBRATION_DESIGN.md), [data and execution rules](../DATA_AND_EXECUTION.md), [execution encyclopedia](execution.md), and [V4 arithmetic foundation](../../goldedge/v4_cost.py). V4 documentation describes a design plus an isolated scenario-arithmetic foundation, not a calibrated or released execution engine. No tests, engine, strategy run, broker capture or market outcome was accessed or changed.

## Existing methodological strengths

1. **Evidence modes are separated.** The design distinguishes legacy reference, hypothetical scenario and future broker-calibrated modes; unknown remains unknown; a scenario is not selected because it makes a strategy pass.
2. **Spread is embedded in the executable side.** Buy at ask and sell at bid. Stress widening changes hypothetical sides around a fixed midpoint once. Adding a second spread charge to those fills would double count.
3. **Delay and residual are conceptually distinct.** Selecting a later eligible quote prices movement during latency. Any residual must be measured relative to that executable-side quote rather than charging the same movement again.
4. **Contract size, lot grid, tick rounding and minimum order are explicit.** Risk size rounds down; below-minimum exposure abstains rather than rounding up.
5. **Fee, carry and currency events are intended as separate cash entries.** The specification does not silently treat an unknown conversion or rollover as zero.
6. **Unsupported execution states fail closed.** The first release is scoped to full market fills; pending, limit, partial and queue behavior are deferred. Unresolved exits remain visible.
7. **The isolated price-accounting identity is useful.** The arithmetic primitive decomposes decision-mid movement, quoted side, hypothetical band adjustment, residual and rounding. Its round-trip check enforces midpoint gross less price shortfall equals fill gross; entry and exit fees are then deducted separately. This establishes synthetic accounting consistency only. The function accepts an already selected quote and explicit residual; it does not select a causal fill or calibrate costs.
8. **Prospective evidence remains separate from historical strategy data.** COST-001 and the broker-pilot schedule remain future, separately governed workstreams. This study initiated no collection.

## Identified gaps and risks

### A. Arithmetic foundation is not a calibrated execution model

The current isolated Decimal arithmetic defines a contract with units, tick and lot bounds; a fee with kind, rate, minimum and cash rounding; and a scenario with spread multiplier and hypothetical price bands. Those objects do not themselves carry dated account/symbol/provider identity, quote/profit/account currency, conversion event, empirical latency distribution, order lifecycle or fill record. That is acceptable for the isolated primitive, but blocks a calibrated or account-currency claim.

The pure calculation takes a decision midpoint and supplied bid/ask plus a supplied residual. It does not choose an eligible quote, model queue position or observe order-send/ack/fill latency. A scenario band increment is an assumed quote-price amount, not observed depth. “Delay” is a midpoint movement from the supplied decision reference to supplied quote; without time provenance it is only an attribution input.

### B. Fee units and fee scope need explicit provenance

The arithmetic can scale per-lot or notional amounts and apply a minimum/cash rounding for each fill call. It does not itself carry a fee-currency code, nor distinguish an order-level minimum from a per-side/per-deal minimum. Product commissions may be per-side, per-lot, notional-based, subject to minimums or posted in a different currency. A partial-fill extension could multiply a per-order minimum if applied per fill. The design profile calls for richer provenance; the primitive is not that profile.

<a id="institutional-equity-execution-versus-retail-cfd"></a>

### C. Quote evidence does not establish fillability or impact

A broker bid/ask record directly supports quoted spread and quote freshness. It does not establish whether the intended size could fill there, whether the order is rejected/requoted/partially filled, actual execution delay, queue priority, slippage or dealer/liquidity-provider routing. A broker quote book, where exposed, may be indicative, broker-specific or limited to its liquidity pool; absent verified semantics it is not consolidated market depth.

A CFD position small relative to exchange volume may have negligible direct exchange impact, but GoldEdge cannot infer this from account size alone. The CFD provider may internalize, hedge, aggregate or route risk under its own policy. Spread may vary by size tier or volatility, but the current evidence does not show how. Conversely, an uncalibrated institutional impact curve could overstate costs. The most defensible current treatment is quote-side execution, known contractual charges and clearly labeled residual/gap scenarios.

### D. I-Star is not currently identified for CFDs

I-Star uses order size divided by average market volume, volatility and participation. GoldEdge’s CFD tick data does not provide consolidated executed volume, actual parent orders, market imbalance or verified depth. Quote updates/tick frequency cannot substitute for traded volume. The book’s coefficients are U.S. equity, institutional/order-population estimates and are not portable to XAUUSD, EURUSD, US100 or US500 CFDs. A nonlinear model with unobservable ADV/POV would manufacture precision.

Observed midpoint reversal, spread widening or a quote band cannot identify temporary versus permanent impact. That decomposition needs order-linked observations and a defensible counterfactual or comparison design. Without it, report impact as unknown or as an explicit scenario, not measured.

### E. Account-currency and cash-event dimensions are not yet represented by the primitive

Price shortfall is price × quantity. Contract multiplier produces quote-currency cash; commissions may be in another currency; financing/dividend adjustments and currency conversion are booked cash events. Points, ticks, pips, bps, per-lot cash and round-trip account cash cannot share one unlabeled scalar. The current primitive’s output has no explicit currency field or FX conversion event. The design document correctly reserves that for future ledger work.

## Necessary improvements before any calibrated V4 cost claim

These are proposals for later design/implementation review, not changes made here.

| Priority | Improvement | Rationale | Evidence and limits |
|---|---|---|---|
| Necessary 1 | Attach units, currency, fee scope, provider/account/symbol, effective time and evidence provenance to each field/profile. Distinguish quote price, per-lot/per-side/per-order fee, notional fee, account cash and bps denominator. | Prevents dimension errors, fee-minimum multiplication, accidental cross-symbol reuse and unsupported calibrated labels. | V4 profile design already points this way; dated broker rules still must be verified. |
| Necessary 2 | Preserve one attribution identity: decision/arrival movement + execution relative to executable side + explicitly modeled residual/rounding + explicit fees/carry/FX once. Identify observed versus assumed components in each result. | Makes spread double counting and latency/slippage overlap auditable; separates price shortfall from cash charges. | V4 has a synthetic price identity; no test was run and it is not validated against fills. |
| Necessary 3 | Before completed-execution claims, capture intended order quantity/clock, eligible quote, request/ack/fill/cancel events, actual deal price/size/fees, rejected/partial/unfilled status and fixed terminal mark. | Without the attempted-order denominator, fill-only slippage is selected and misses opportunity cost and failure risk. | Passive quotes cannot provide these records. This does not authorize or change the broker-pilot schedule. |
| Necessary 4 | Keep spread, broker-specified fee, financing/conversion, latency/delay movement, residual slippage, size adjustment and gap scenario as separate measured/assumed fields. Never add spread on top of already executable ask/bid. | Stops double counting while retaining costs not contained in the quote. | Follows D46 Ch. 3 and the current accounting design. |
| Necessary 5 | Treat quote-derived spread/freshness as quote-only evidence. Require actual fills for realized slippage, partial/reject/latency distributions, and an identified design for size response. Keep market impact unknown without a valid calibration basis. | The order-to-market counterfactual and fillability are absent from passive quotes. | D46 Chs. 4–5, 11–12; D47–D51. |
| Necessary 6 | Specify an event cash ledger for commission minimums, financing/rollover, index cash adjustments and FX conversion with dated source and currency. | Intraday trading avoids some rollover only if it closes before the applicable cutoff; account and product terms differ. | Current terms were not verified. |
| Necessary 7 | Calibrate and validate by broker/platform/symbol/account, side, order type, size band, session and volatility/liquidity state; preserve rejects and tails. Keep calibration separate from prospective validation. | Cost distributions vary with regime and execution selection; an average from a narrow sample is not a stress bound. | Derive sample counts from target precision and dependence; no universal n≥100 or 20-day rule. No study is authorized here. |
| Necessary 8 | Carry cost-estimation uncertainty into net-performance and path-risk uncertainty. Predefine base/adverse/stress scenarios or parameter draws; do not choose after observing strategy performance. | A point estimate hides model misspecification and correlated stress costs. | Integrates Aronson/Pardo controls; scenarios remain assumptions until calibrated. |

## Optional improvements and model complexity

These require the necessary evidence and should answer a demonstrated error question.

- **Optional:** Fit a nonlinear or temporary/permanent impact model only if actual order-size records show material size response over the intended range and the model improves cost forecasts on a separate time/order sample. Report uncertainty, residual tails and parameter sensitivity.
- **Optional:** Add participation/VWAP models only when relevant market-wide prints/volume are observed and execution genuinely follows that objective. Broker CFD quote counts are not a proxy.
- **Optional:** Add passive/limit queue, partial-fill and dealer-requote simulation only when venue semantics and matching order/fill records are known.
- **Optional:** Add a rolling session/state cost index if stable observations support it; lock a reference order profile and disclose breaks after product-spec or provider changes.
- **Not necessary now:** Institutional multi-asset impact optimization, dark-pool logic, order-book resilience estimation or a universal I-Star curve for four CFDs. Their input variables and problem scale are not established for GoldEdge.

More model complexity is justified only by independently measured improvement in execution-cost forecasts. With unobservable inputs or weakly identified parameters, the simpler side-quote + known fee + separately labeled uncertainty scenario is more defensible.

## Conceptual instrument applicability

This is a list of conventions to verify, not current product specifications. No dated FTMO symbol contract, commission, swap or session terms were fetched.

| Instrument | Convention to verify | Cost drivers to measure for a 15-minute–6-hour horizon | Data limits / unverified factors |
|---|---|---|---|
| XAUUSD | If a selected CFD is quoted in USD per troy ounce, confirm cash value per price unit per lot, tick, lot step and account-currency conversion. Do not infer contract ounces from the symbol name. | Broker bid/ask by session and volatility/news state; commission; side fills/residual; cutoff/rollover if held; gap and market-open conditions. | No single consolidated retail CFD depth/volume. Quotes alone do not establish global gold liquidity or fillability. News and broker liquidity source require prospective evidence. |
| EURUSD | FX convention is commonly USD per EUR with a 0.0001 pip, but verify symbol tick/digits and contract lot on the chosen account. | Session and release/rollover spread, actual order latency/fills, commission, conversion if account currency differs, carry if past cutoff. | OTC FX is fragmented; broker quote/tick count is not total FX volume or interbank depth. Tick/pip cash value is product/account-specific. |
| US100 CFD | Verify whether price is index points and cash per point/lot, tick, session, commissions, financing and any cash adjustment. | U.S. cash/futures session and reopen gaps, volatility/news spreads, fills near session boundaries, holding over cutoff. | Underlying futures/order-book volume is not CFD fillability; broker symbol may reference a cash index or another pricing stream. |
| US500 CFD | Verify whether price is index points and cash per point/lot, tick, session, commissions, financing and any cash adjustment. | Session-dependent observed spread and fill data; releases, close/open conditions and overnight holding. | S&P futures/ETF volume is not automatically CFD volume or depth; no quote-only market-impact estimate. |

Existing historical bid/ask archives can describe that source’s quoted spread and timestamp freshness only within their declared access domain. They cannot certify current FTMO costs or actual historical fills.

## Future calibration framework

No collection, execution experiment, pilot rescheduling or order placement was performed.

1. **Passive quote phase (read-only, only under the existing approved future plan):** use time-sampled two-sided quotes and retain missing/stale/crossed events. Estimate session/state spread distributions, freshness, widening and uncertainty. This measures a quote process only.
2. **Fill-evidence phase (separately authorized):** retain every intended attempt’s product/account profile, order type/side/size, decision and submit clocks, acknowledgement, eligible quotes, modifications/cancel requests, rejection/partial/final fills, price and cash fees, terminal benchmark and open exposure. This enables realized shortfall/slippage for that attempted-order sample; it still does not by itself identify causal market impact.
3. **Stratify before analysis:** broker/platform/product version, side, size/notional/lot band, time-of-day/session, order type, holding horizon and past-only volatility/liquidity state. Preserve all failed orders and tail costs.
4. **Sample size and dependence:** define target precision for median/upper quantiles/tail loss, then calculate required independent order/day blocks under the intended clustering/resampling method. Quotes and fills within a day/order are dependent; raw tick count is not effective sample size. Rare p99/tail claims require broader independent coverage than a short pilot can usually provide. Report intervals and missingness by stratum.
5. **Separate fit from check:** fit any cost model on its declared calibration sample. Preserve a chronologically later prospective validation slice; do not keep revising the model against it. Monitor dated specification and behavior breaks.
6. **Propagate uncertainty:** report typical and stressed cost distributions, not just mean bps. Model joint stress where spread, volatility, latency and slippage may worsen together. If performance depends on unknown costs, retain the result as scenario-sensitive/inconclusive rather than selecting the favorable profile.
7. **Assess funded-account relevance separately:** use current dated FTMO rules and the strategy’s causal equity path, intraday cash adjustments, gaps and internal loss buffer. Execution-cost evidence alone cannot show passing probability or survival.

This is a conceptual future measurement framework. It does not amend COST-001, change the January 2027 broker pilot, authorize access or alter any experiment.
