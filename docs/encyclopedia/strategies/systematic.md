# Systematic allocation, risk transfer and event execution

[Catalog conventions](README.md) govern availability, entry timing, sizing, exits and evidence. Each rule below is one reproducible example of a family. Controls and empirical boundaries are part of the entry.

<a id="st-037"></a>

### ST-037 · Sector-neutral machine-learned ranking / stock selection

**Idea and practitioner use.** A flexible mapping can detect interactions between valuation, trend and liquidity that a single rank misses. Prediction and weighting remain separate choices.

**Observable rule.** At monthly rebalance fit a ridge model to past monthly excess returns using lagged sector-normalized value and momentum. Tune penalty on earlier inner time folds. Rank current observable predictions within sector. Buy top quintile, short bottom subject to borrow.

**Management.** Replace on next rebalance, retain delisting payoffs and charge borrow, impact and turnover. Freeze features, forecast horizon and universe before comparing to boosted trees.

**Market, implementation and failure.** Point-in-time equity or multi-asset cross-section, monthly, high data requirements. Automatable. Unseen companies, reporting lag, changing coverage, short capacity and correlated features can erase benefit.

**Evidence and falsification.** S08 supports nonlinear interactions in a specified US sample; no direct result for this implementation. E0. Compare to equal-weight independent ranks at matched beta and turnover, with identical training and costs.

<a id="st-038"></a>

### ST-038 · Regime-conditioned allocation / filtered state switching

**Idea and practitioner use.** Latent volatility or participation states may alter the risk of an existing sleeve. Practitioners shrink positions when the filtered risk state is high.

**Observable rule.** Fit two-state return-variance model in past-only training, label high state by its variance there. Scale frozen base exposure by 0.5 when filtered probability exceeds .7 as an example. Freeze fit, update schedule and state label.

**Management.** Re-evaluate after each completed day. Avoid repeated trades by a predeclared no-trade band or fixed weekly schedule. Never smooth with future observations.

**Market, implementation and failure.** Liquid markets with marked daily returns, days/weeks. Automatable. Rare states and label switching create instability. Late detection after a jump or deleveraging into a rebound can worsen risk.

**Evidence and falsification.** L2 T03 defines filtering; S16–17 in L2 challenge simple portfolio timing. Kaufman treats ER/noise and volatility as possible state or risk inputs, not future direction proofs (D45, Chs. 17 and 20, pp. 731–751, 791–814). E0 local policy. Compare against a transparent lag-vol or fixed-state rule at matched average exposure, charges and tail target.

<a id="st-039"></a>

### ST-039 · Portfolio rebalancing bands / no-trade region

**Idea and practitioner use.** When exposures drift, immediate restoration incurs costs; accepting some drift trades tracking error against friction.

**Observable rule.** Set strategic weights and permissible bands before the period (e.g. target 50/50, ±5 percentage points). Trade back to a specified boundary or target once weights leave band after a fixed mark. No directional forecast required.

**Management.** Terminate at mandate change or fixed evaluation date; account taxable lots, cash flows and actual fills. Fix whether trade to target or band edge.

**Market, implementation and failure.** Multi-asset ETFs, futures or liquid stock portfolios, days/months. Automatable with account data. Correlated shocks, trading during illiquidity or trending markets change cost and tracking risk.

**Evidence and falsification.** [D26](../sources.md#d26) cost-aware allocation framework; no E2 endorsement of fixed band width. Compare tracking error, total wealth and net turnover versus calendar and buy-and-hold rebalancing using identical contributions.

<a id="st-040"></a>

### ST-040 · Cash–futures basis / index arbitrage

**Idea and practitioner use.** A replicating basket and a dated future have related terminal payoffs. Tradability depends on funding, dividends, borrow and exact settlement.

**Observable rule.** Compute tradable basket ask plus financing minus known dividends versus bid on same-expiry index future. Enter opposite legs only when locked-in conservative spread exceeds all estimated costs and a fixed buffer. Reverse direction requires borrow and deliverability checks.

**Management.** Hold to synchronized settlement or predefined convergence; hedge failed fills and constituent changes. Specify settlement auction and dividend uncertainty.

**Market, implementation and failure.** Liquid equity index futures vs cash basket or tracking ETF, intraday to expiry. Institutional automation needs live constituents, executable depth, lending and margin. ETF tracking differences can remove hard parity.

**Evidence and falsification.** E1 under replication assumptions; L2 S18 concerns price discovery, not free arbitrage. E0 net capacity. Compare realized paired payoff to cash funding including tracking-error and order-failure stress.

<a id="st-041"></a>

### ST-041 · Bull call spread / debit vertical

**Idea and practitioner use.** Express a bounded bullish view while selling some upside to reduce cost. Source of any advantage is forecast or execution, not constructing the spread.

**Observable rule.** Buy call K₁, sell call K₂>K₁ with same underlying, style and expiry. Entry at executable package debit d. Example K₁ near spot, K₂ 5% above, only after an independently defined bullish signal.

**Management.** Terminal P&L=min(max(S−K₁,0),K₂−K₁)−d per unit. Max contractual profit K₂−K₁−d and max loss d under matched expiry settlement, before fees. Manage early assignment and exercise funding.

**Market, implementation and failure.** Liquid stock/index options, days/months. Package quotes plus settlement/assignment data. Automatable if legs fill jointly or residual exposures are managed. Wide or stale wing quotes can dominate.

**Evidence and falsification.** [D20](../sources.md#d20)/[D21](../sources.md#d21) and OIC bull-call payoff, E1. E0 forecast. Compare to matched initial-delta stock position and long call, accounting for capped tail, financing and execution. [OIC](https://www.optionseducation.org/strategies/all-strategies/bull-call-spread-debit-call-spread)

<a id="st-042"></a>

### ST-042 · Inventory-aware intraday index hedge / overlay

**Idea and practitioner use.** Portfolio manager needs to reduce beta temporarily without selling numerous names. Index futures can provide a fast but imperfect hedge.

**Observable rule.** Estimate β from past returns, choose target β*. In linear contracts, hedge contracts≈(β*−β)×portfolio value/(futures price×multiplier). Round to tradable units and cap margin. Submit on predeclared risk/time condition.

**Management.** Lift hedge at expiry of mandate or fixed end time. Rebalance only at preset drift band. Monitor both core portfolio and hedge marks and cash collateral.

**Market, implementation and failure.** Equity portfolios with futures, intraday to weeks. Requires contemporaneous holdings, marks, beta and basis. Automatable. Sector mismatch, overnight moves and stressed beta changes leave residual risk.

**Evidence and falsification.** E1 linear beta arithmetic under fixed exposures, S09 factor attribution, L2 S18 venue details. E0 hedge performance. Compare reduction in variance and tail losses after hedge costs versus proportional sales and fixed hedge ratio.

## Study 010 implementation links

[Carver's risk regime multiplier](../study-010-strategy-cards.md#ge-s010-13) is a continuous within-instrument forecast adjustment in the ST-038 family. The [discrete optimizer](../study-010-strategy-cards.md#ge-s010-25) moves the order buffer from instrument position to portfolio tracking risk, extending ST-039. Compare path risk and tracking error at matched exposure before attributing gains to the underlying signal.
