# Derivatives, hedges and portfolio overlays

[Catalog conventions](README.md) govern availability, entry timing, sizing, exits and evidence. Each rule below is one reproducible example of a family. Controls and empirical boundaries are part of the entry.

<a id="st-031"></a>

### ST-031 · Covered call / buy-write

**Idea and practitioner use.** Selling upside convexity earns premium and may suit an investor willing to sell shares at strike. Premium is compensation for an obligation.

**Observable rule.** At a fixed monthly rebalance buy/hold shares and sell covered call with predefined nearest 30-day tenor and strike nearest 105% of spot. Match multiplier. At expiry gross value per share=min(Sₜ,K)+premium before financing.

**Management.** Roll or accept assignment by fixed policy. Model early exercise, dividend and ex-date, expiry convention and physical delivery. If stock falls materially most downside remains.

**Market, implementation and failure.** Listed stock/ETF options, weeks. Point-in-time option chains and underlying corporate actions. Automatable with assignment model. Call spread eats premium; sharply rising market forfeits upside.

**Evidence and falsification.** [D20](../sources.md#d20) payoff, E1. [D21](../sources.md#d21) contract detail. Economic performance E0. Compare at both equal capital and matched delta to underlying; decompose dividend, beta and option premium. Cash premium is not immediate economic profit.

<a id="st-032"></a>

### ST-032 · Long straddle / long event volatility

**Idea and practitioner use.** A large move can outweigh two option premiums. Traders buy convexity when their move forecast differs from the implied distribution.

**Observable rule.** Buy call and put at same strike K, expiry, multiplier near spot, using both asks. Expiry P&L/unit=abs(Sₜ−K)−(call+put premiums), before costs. A pre-event entry must fix cutoff.

**Management.** Sell both legs at fixed pre-expiry horizon or settle. Mark on executable sides. Pre-expiry P&L also responds to implied volatility, time, carry and skew.

**Market, implementation and failure.** Stocks, indices, options on futures; days/weeks. Need live chains, real quotes, exercise style. Automatable. IV collapse after event can lose money despite correct direction. Four spreads if legs round-trip.

**Evidence and falsification.** [D20](../sources.md#d20)/[D21](../sources.md#d21) payoff, Q03 empirical lead with specific sample. No validation of event premium rule. Compare to event-matched straddle at equivalent moneyness and implied move, after fees. E0 for selection.

<a id="st-033"></a>

### ST-033 · Delta-hedged volatility trading / gamma scalping

**Idea and practitioner use.** Option convexity and repeated hedging exchange realized variation for theta and hedging costs. Long gamma buys underlying after declines and sells after rises.

**Observable rule.** Choose one liquid option pair/straddle. At fixed schedule estimate current model delta and trade −delta×multiplier×contracts underlying net of existing hedge. Require documented model/IV inputs known then.

**Management.** Terminate at fixed maturity/tenor, account cash, borrow, dividends, fees and overnight gap before hedge. Distinguish spot P&L from option mark change.

**Market, implementation and failure.** Liquid listed options, intraday hedging over days/weeks. Synchronized chains and hedge quotes, rate/dividend curves, assignments. Automatable conditionally. Discrete hedges, jumps, skew changes and stale marks dominate.

**Evidence and falsification.** E1 local expansion dV≈ΔdS+½Γ(dS)²+Θdt+νdσ; higher terms matter. [D21](../sources.md#d21)/[D22](../sources.md#d22). E0 for profit. Compare rehedging schedules under identical option entries and estimate cost versus residual risk, counting every schedule.

<a id="st-034"></a>

### ST-034 · Protective put / portfolio insurance

**Idea and practitioner use.** Pay premium for a contractual floor on the matched underlying at expiry. Practitioners exchange expected carry for protection against severe loss.

**Observable rule.** Hold one share equivalent and buy put at K, same settlement mapping. Gross payoff=max(Sₜ,K), net subtract initial stock and put prices. Example monthly or quarterly tenor, 95% strike purely illustrative.

**Management.** Roll at fixed days-to-expiry; mark puts at executable bid for liquidation. Index put on stock portfolio has basis risk and cannot create an exact floor.

**Market, implementation and failure.** Stocks, equity indices, commodity ETFs with liquid options. Automatable. Put premium, skew, expiry gaps and imperfect coverage can erode utility; protection depends on horizon.

**Evidence and falsification.** [D21](../sources.md#d21)/E1 payoff. E0 portfolio benefit. Compare equal-starting-capital alternatives including holding cash for equivalent downside budget; score terminal wealth and path drawdown separately.

<a id="st-035"></a>

### ST-035 · Volatility targeting / inverse-risk allocation

**Idea and practitioner use.** Risk is more forecastable than signed return in some markets. Traders scale an existing position down as estimated risk increases.

**Observable rule.** Given predetermined signal s, choose w=s×min(cap,target/max(σ̂lag, floor)); lagged σ̂ uses completed daily returns. Include contract and lot rounding. Compare fixed-size s.

**Management.** Resize on fixed daily/weekly calendar or a stated no-trade band. Stress leverage after quiet periods; liquidation and fees at rebalance.

**Market, implementation and failure.** Multi-asset sleeves, daily/weekly, past returns and marks. Automatable. Realized volatility lags jumps; leverage and turnover can consume gains. Vol targeting (1/σ) differs from inverse variance (1/σ²).

**Evidence and falsification.** L2 S14/S16–17 offer related evidence and real-time counterevidence. E0 current overlay. Compare tail risk AND net payoff at similar average risk, versus constant exposure.

<a id="st-036"></a>

### ST-036 · Cointegrated futures calendar spread / term-structure relative value

**Idea and practitioner use.** Storage, transport and delivery link different expiries, but seasonal convenience yields and constraints allow persistent dislocations.

**Observable rule.** For same deliverable asset form spread Fnear−βFfar using tradable contracts, estimate seasonal mean/scale and β only in training. Fade a specified positive residual z>2 if both contracts outside delivery exclusion.

**Management.** Exit on z=0, fixed max hold or before first notice. Replay partial fills and separate margin for nonrecognized offsets.

**Market, implementation and failure.** Commodity or rate futures, days/weeks. Need leg quotes, contract specs, delivery schedules and dated rolls. Automatable. Squeezes and seasonality shifts can destroy a historical spread anchor.

**Evidence and falsification.** [D13](../sources.md#d13) term structure, S05 inventory; neither demonstrates seasonal convergence. Test matched month pairs without residual timing, paying both legs. E0.

**Chan Study 002.** Under a simple futures curve model, a market-value-balanced long-far/short-near spread is driven by curve slope (roll return), not spot direction. A stationary spread therefore needs a stable, mean-reverting curve relation. Chan reports one crude-oil example but also shows plausible commodity spreads that fail after regime changes; season, delivery, contract rolls and synchronized executable legs must be modeled. His reported backtest is not GoldEdge evidence ([D34](../sources.md#d34), ch. 5, printed pp. 118-131).
