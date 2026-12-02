# Study 008 — Expected-return mechanism matrix

This retrieval matrix expands existing strategy families rather than creating duplicate rules. REM IDs refer to a return-generating explanation, not a strategy, GoldEdge hypothesis or claim of current profitability. Evidence status applies only to the named source population. GoldEdge transfer and net profitability remain untested.

| ID | Mechanism | Who may accept the other side / source of return | Main horizon | Observable inputs needed | Evidence | Existing strategy references |
|---|---|---|---|---|---|---|
| REM-001 | Broad equity risk premium | Risk-averse investors transfer equity downside exposure to investors willing to hold risky claims; cash-flow growth and repricing also contribute. | Years to decades | Total-return index, distributions, cash rate, valuation and financing | E2 historical premium; not intraday predictive evidence | MC-003; ST-035 |
| REM-002 | Value and valuation convergence | Investors pay for expected growth or avoid distressed “cheap” claims; value holders bear prolonged underperformance and bad-state/liquidity risk. | Years, sometimes longer | Point-in-time valuation ratios and investable cross-section | E2 published cross-sectional history; interpretation contested | ST-024 |
| REM-003 | Time-series momentum / trend | Hedgers transfer price risk; speculators accept directional exposure. Slow information/capital and systematic risk are competing explanations. | Empirically often months; shorter transfer must be separately justified | Past-only returns/prices, contract returns, volatility and trading costs | E2 across liquid futures at 1–12 month horizons; GoldEdge intraday transfer E0 | ST-001/002/021/022 |
| REM-004 | FX carry | A high-yield currency position earns differential if spot does not depreciate enough; funding-currency holders and hedgers may value safety or liabilities. | Weeks to years, with crash risk | Matched-horizon rates/forwards, spot, collateral, financing, options/positioning for risk | E2 carry and risk-factor research; E0 for CFD current returns | ST-026 |
| REM-005 | Commodity curve carry / roll | Futures holders may earn roll or convenience-yield compensation; producers/consumers hedge uncertain supply and inventory needs. | Contract roll to months | Dated futures curve, spot basis, storage/convenience, roll, collateral | E1 term-structure mechanism; E2 historical commodity samples; CFD transfer E0 | ST-025; MC-006 |
| REM-006 | Variance, correlation and skewness premia | Option buyers pay for convex insurance; sellers bear jump, correlation, volatility-of-volatility and tail exposure. | Option tenor to years | Synchronized option surface, realized variance, hedge and financing data | E2 option-sample studies; no option-derived GoldEdge evidence | ST-031–034; DV-004/005 |
| REM-007 | Liquidity and funding risk | Investors demand return for holding hard-to-sell assets or providing liquidity in stress; buyers of immediacy pay spread and impact. | From execution interval to long horizon, depending on the estimand | Trades/fills, two-sided quotes, depth, financing, market liquidity and returns | E1 liquidity-risk model; E2 NYSE/AMEX stock tests; CFD risk premium E0 | EX-014; MC-013/016; IN-034 |
| REM-008 | Duration and credit premia | Investors earn compensation for inflation/rate duration, default, recovery, downgrade and liquidity risk; borrowers and hedgers purchase funding certainty. | Months to years | Curve, spread, defaults, recovery, inflation, financing and contract roll | E2 historical bond/credit samples; not a CFD intraday edge | MC-007; ST-036 |
| REM-009 | Growth and inflation state exposure | Investors price cash flows and payoffs that covary with growth, inflation, real rates and risk-bearing capacity. | Business cycle to multi-year | Point-in-time macro series, release vintages, yields and asset returns | E1 factor interpretation; E2 historical return decompositions; short-horizon transfer E0 | ST-030/038; QM-005 |
| REM-010 | Underreaction, overreaction and long-horizon reversal | Informed traders, extrapolators, contrarians and constrained arbitrageurs create delayed adjustment or overshoot; risk can mimic mispricing. | Days to years, mechanism-specific | Dated information surprise, price response, analyst/positioning evidence, benchmark | E2 mixed across markets/horizons; causal explanation often unidentified | ST-003/006/008/043; BH-006 |
| REM-011 | Crowding, funding constraints and forced flow | Leveraged holders may be compelled to liquidate; counterparties provide scarce liquidity or buy distressed exposure at a discount. | Event to crisis; path dependent | Positions, leverage/margins, flows, funding, depth, fills and synchronized returns | E1 feedback mechanism; E2 selected crisis studies; local participant identity unknown | MC-016; ST-020/042; RK-011 |
| REM-012 | Calendar / seasonal return | Predictable production, hedging, liability, rebalancing or attention schedules can create temporary supply/demand pressure; risk premia can also vary by date. | Calendar/event-specific | Point-in-time schedule, full eligible opportunities, matched clock and executable quotes | E2 historical monthly patterns; many intervals and stories are selection-sensitive | ST-029; TS-006; Q02 |

## Mechanism cards

<a id="rem-001"></a>

### REM-001 · Broad equity risk premium

**Representation.** The ex post excess return is total investment return minus a declared cash benchmark. A pricing model can write expected excess return as \(E[R_i]-R_f=\beta_i^\top\lambda\), where \(\beta_i\) is factor exposure and \(\lambda\) is compensation. A realized positive long-run average does not identify a short-horizon forecast or a unique factor.

**Participants and persistence.** Investors who need safer, more liquid assets sell or hedge equity exposure; investors with long horizons and risk-bearing capacity accept it. Compensation may persist because people value safety, have liabilities or limited drawdown capacity. It can fail for long periods and become negative during crises.

**GoldEdge relevance.** A US100 or US500 CFD's rising price may contain broad equity drift. That is a benchmark exposure, not evidence that a timing rule adds alpha. Use a matched, costed exposure baseline under the frozen protocol. XAUUSD or EURUSD is not a substitute for an equity total-return portfolio.

**Costs, tails and evidence.** Price-only CFDs omit dividends and have financing/roll terms; index exposure can gap and exhibit clustered losses. The long-term equity premium is E2 in many historical samples, but no universal future premium or 15-minute edge follows. See D52, Ch. 8, pp. 211–241, and Ch. 21, pp. 621–641.

<a id="rem-002"></a>

### REM-002 · Value and valuation convergence

**Representation.** Book valuation indicators include price-to-book, earnings yield and dividend-discount measures. In a relative portfolio, rank the same contemporaneous valuation measure across eligible assets; value is not one universal accounting ratio. A valuation gap can close through price change, cash-flow growth, or both.

**Participants and persistence.** Buyers of popular growth claims accept expensive prices because they expect sustained growth. Value buyers hold unpopular, distressed or less liquid claims and accept long, uneven convergence. Rational risk and bad-state exposure are competing explanations for the same return pattern.

**Horizon/data.** Primarily years; require point-in-time fundamentals, historical membership, sector/industry comparability, corporate actions and investability. Fundamentals are not in ordinary CFD ticks and are not an intraday feature. Index CFDs do not enable stock-level long-short selection.

**Costs, tails and evidence.** Concentrated sector, leverage and liquidity exposures can dominate; value can underperform for long periods and suffer in funding stress. The book's source-reported examples and De Bondt–Thaler's monthly-stock reversal sample are E2 for their specified equity populations, not evidence for a 15-minute price fade. See D52, Ch. 12, pp. 381–411; D60; ST-024.

<a id="rem-003"></a>

### REM-003 · Time-series momentum and trend

**Representation.** A generic past-only signal is \(m_{i,t}^{(L)}=\sum_{j=1}^{L}r_{i,t-j}\), with direction \(\operatorname{sign}(m)\). Risk sizing, instrument return construction, rebalance timing and exit rules are separate choices. This formula only defines a signal family.

**Participants and persistence.** Commercial hedgers may sell future production or buy future inputs regardless of views; slow capital, staggered information and investor underreaction are possible sources of persistence. Trend followers accept systematic directional and crash risk. Other traders may provide the opposite side to rebalance or mean-revert exposure. The dominant mechanism can vary by market.

**Horizon/data.** MOP document persistence at one to twelve months across 58 liquid futures/forwards from 1985–2009, with some longer-horizon reversal. This is not a result at 15 minutes to six hours. Intraday versions need a separate participant mechanism, time-stamped price/quote data and execution measurement. CFD bars can form past-only price features but do not expose futures rolls, market-wide volume or hedger identities.

**Costs, tails and evidence.** Churn and whipsaw can overwhelm a small signal; gap losses and crowded unwind are possible. Hurst et al. provide a further long-run trend-following study back to 1880, but its constructed trend portfolios and market coverage are not a CFD intraday test. E2 applies to source samples; GoldEdge applicability is E0. See D52, Ch. 14, pp. 451–471; LIT-002 S08/S09; D58; ST-022.

<a id="rem-004"></a>

### REM-004 · FX carry

**Representation.** If s is log home-currency units per unit of the higher-yield currency H, a small-return carry approximation is \(R\approx(i_H-i_L)\Delta t+\Delta s\), before financing basis and trading costs. The rate horizon, quote direction and contract must match. A CFD swap charge is not a forward rate differential.

**Participants and persistence.** Yield seekers fund in low-yield currencies; investors, firms and institutions may hold lower-yield currencies for safety, liability matching or hedge needs. Carry survives because the buyer accepts crash risk, correlated exposure, financing constraints and sometimes unpopular funding currency short positions. It is not risk-free arbitrage.

**Horizon/data.** Weekly/monthly/multi-month rate, forward and spot information; carrying overnight is essential to the usual return source. Intraday CFD quotes do not show matched forward points or participants' leverage and positioning. Public rate decisions and economic calendars provide context, not a carry portfolio return.

**Costs, tails and evidence.** Crash/unwind losses can be sudden and negatively skewed. Menkhoff et al. find global FX volatility risk prices a large share of cross-sectional carry returns in their five portfolios; Brunnermeier et al. link positive rate differentials to crash risk and speculative positions. Both are published FX results, not current EURUSD retail CFD calibration. See D52, Ch. 13, pp. 421–451; D53–D54; ST-026.

<a id="rem-005"></a>

### REM-005 · Commodity curve carry and roll

**Representation.** A commodity futures curve depends on rates, storage, convenience yield, inventory and contract details. A long futures return combines the futures price change and collateral return; rolling exposure through a curve creates term-structure gains/losses. Keep spot move and roll effects in a consistent accounting decomposition.

**Participants and persistence.** Producers and consumers hedge future supply or input prices; investors may accept storage, curve and basis risks. The hedger may willingly pay to secure price certainty. Curve compensation can change with inventory, disruptions and delivery constraints.

**Horizon/data.** Requires a contemporaneous chain of dated contracts, contract specs, actual roll calendar and collateral conventions. A spot gold CFD quote or CFD tick activity does not reveal the futures curve or convenience yield. Broker overnight financing is a separate contract charge.

**Costs, tails and evidence.** Roll, spread and basis slippage, limits, negative-price possibilities and delivery mismatches can make continuous-futures proxies unrealistic. E1 for the curve mechanism; E2 in historical commodity studies is product- and period-specific. Intraday GoldEdge transfer is E0. See MC-006, ST-025, D52, Ch. 14, pp. 451–471, and Ch. 22, pp. 641–661.

<a id="rem-006"></a>

### REM-006 · Variance, correlation and skewness premia

**Representation.** A variance-risk estimate compares a risk-neutral option-implied variance measure with an expected physical realized-variance measure over a matched horizon. The variance payoff is nonlinear; a simple volatility forecast or ATR is not the option premium. Correlation risk concerns how component variance co-moves; skewness risk concerns asymmetric tail prices.

**Participants and persistence.** Option buyers pay for convex insurance, crash protection and portfolio relief. Sellers may earn compensation for taking gap and tail risk that ordinary investors cannot warehouse. There can be common volatility, correlation and liquidity exposures.

**Horizon/data.** Requires options by strike and expiry, synchronized underlyings, rates/dividends, hedge records and realized variance. GoldEdge's CFD price bars and quotes do not include an option surface. An option premium cannot be transformed into a directional CFD strategy by using realized volatility alone.

**Costs, tails and evidence.** Short option/variance positions may have frequent small gains and infrequent large losses, with hedging and basis costs. Carr–Wu use options to estimate variance premia in five indexes and 35 stocks; evidence does not establish a CFD volatility edge. See D56; D52, Ch. 15, pp. 471–501, and Ch. 19, pp. 581–611; DV-004/005.

<a id="rem-007"></a>

### REM-007 · Liquidity and funding risk

**Representation.** Keep quoted spread, realized execution shortfall, market liquidity state and priced liquidity covariance distinct. In an asset-pricing model, required return may depend on expected liquidity and covariances of return/liquidity with market return/market liquidity; this is not the same as charging a spread twice.

**Participants and persistence.** Liquidity demanders pay for immediacy; liquidity suppliers accept inventory/adverse-selection risk. Longer-horizon capital may hold assets that short-horizon constrained investors cannot, earning a premium. Funding needs can reverse the supplier role under stress.

**Horizon/data.** Direct quote spread needs simultaneous bid/ask. Effective/realized spread and shortfall need actual fills. A market-wide liquidity premium needs trade/depth and return data, not a single broker's quote-update count. Broker quote ticks cannot show dealer hedge inventory or total market depth.

**Costs, tails and evidence.** Illiquidity can widen exactly when forced liquidation is likely; a positive long-run premium may be inaccessible to a constrained intraday account. Acharya–Pedersen provide E1 model and E2 NYSE/AMEX stock tests; no CFD calibration. See D55, MC-013/016, EX-014, D52, Ch. 18, pp. 551–581.

<a id="rem-008"></a>

### REM-008 · Duration and credit premia

**Representation.** Bond excess return can be represented as yield income plus price response to yield changes and roll; credit excess return additionally reflects spread, default probability, loss given default, liquidity and optionality. Spread is not pure expected default loss nor a certain forecast of the next price move.

**Participants and persistence.** Borrowers purchase financing certainty; investors bear duration, inflation and default losses. Credit investors may provide capital to lower-quality borrowers and accept severe recession/crisis losses. Bond holders may be constrained by duration liabilities.

**Horizon/data.** Requires dated yield curves, inflation expectations, credit spreads, default/recovery, cash flows and contract details. GoldEdge's four CFDs do not provide direct bond or credit claims; rate-sensitive correlations are proxies, not rate-premium positions.

**Costs, tails and evidence.** Defaults cluster and recoveries decline in bad times; duration gaps, roll, financing, and stale/spread marks matter. Ilmanen's historical bond/credit samples end before the book's 2011 publication. Use as market-risk context only. See D52, Ch. 9, pp. 251–271 (selective review), and Ch. 10, pp. 301–311 (selective review); MC-007 and ST-036.

<a id="rem-009"></a>

### REM-009 · Growth and inflation state exposure

**Representation.** A factor model can express expected return as exposure to state-related risks times their prices. Growth and inflation labels are hypotheses about priced covariance, not directly tradable measurements. The same asset may load on multiple factors and the loadings can change.

**Participants and persistence.** Investors hedge consumption, liabilities and purchasing power. Assets that disappoint when real growth or inflation is already harmful may need higher required return. Cash-flow expectations can also be wrong, making the same premium look like mispricing.

**Horizon/data.** Macro series are low frequency and revised. Useful event data require original release times, vintages, consensus forecasts and market quotes synchronized to them. A public calendar alone gives timing, not a surprise. The book's growth/inflation factor examples concern asset classes and long horizons.

**Costs, tails and evidence.** Regime switching, publication delays and shared USD/equity exposures are central pitfalls. No label built from future NBER phases can be used as a tradable real-time state. Evidence is E1/E2 in source-specific asset-pricing settings; intraday GoldEdge edge E0. See D52, Ch. 16, pp. 511–531, Ch. 17, pp. 531–551, and Ch. 26, pp. 701–721 (selective review); QM-005 and RM-005.

<a id="rem-010"></a>

### REM-010 · Underreaction, overreaction and reversal

**Representation.** A behavioral hypothesis must predict an observable conditional response: e.g. direction and horizon after a timestamped surprise, extreme move or identified flow. A trailing-price reversal statistic alone does not distinguish temporary inventory from bid/ask bounce, rational risk compensation, news, or overreaction.

**Participants and persistence.** Some investors may underweight base rates or slowly react to reliable information; others may over-extrapolate vivid trends. Arbitrageurs may be short-horizon, benchmarked, levered or exposed to career/liquidity risk and therefore unable to immediately correct prices. Counterparties may also be better informed.

**Horizon/data.** Evidence varies by mechanism from multi-month momentum to multi-year reversal. For 15-minute to six-hour study, one needs actual event or order-flow information if the rationale invokes it. Synchronized quote data can test price response but not who traded or why.

**Costs, tails and evidence.** Overnight gaps, spread bounce, reversal selection and context-dependent effects can swamp gross moves. De Bondt–Thaler is E2 monthly equity evidence, not an intraday law. Avoid assigning psychological causes from realized chart shape. See D60; D52, Ch. 6, pp. 131–151, Ch. 7, pp. 151–179, Ch. 12, pp. 381–411; BH-006.

<a id="rem-011"></a>

### REM-011 · Crowding, forced flows and funding feedback

**Representation.** A conceptual leverage spiral can be represented as falling prices increasing margin/funding pressure, which triggers forced selling, further reducing liquidity and prices. This is a causal loop, not a single signed price indicator.

**Participants and persistence.** Leveraged funds, intermediaries and risk-managed accounts may be compelled to unwind; market makers may pull back; less constrained investors can eventually buy distressed risk. Constraints explain persistence because arbitrage capacity can shrink as mispricing grows.

**Horizon/data.** Crises can unfold over days or minutes, but identifying the mechanism requires positions, leverage, margins, order flow, market depth, redemption data or fill records. Public positioning is often delayed and aggregated. Four CFD prices do not identify forced status.

**Costs, tails and evidence.** Gap, nonlinear slippage, spread widening and correlated exposure make the worst state path dependent. A price spike is not proof of short covering or institutional liquidation. Treat as a stress mechanism until participant observables exist. See D52, Ch. 18, pp. 551–581, Ch. 19, pp. 581–611, and Ch. 20, pp. 611–621; D53; MC-016 and RK-011.

<a id="rem-012"></a>

### REM-012 · Calendar and seasonal return

**Representation.** A calendar effect is a conditional return difference for an as-of known schedule versus a clearly defined same-clock baseline. Its explanatory mechanism may be production, hedging, rebalancing, tax, liquidity, event risk or attention.

**Participants and persistence.** Scheduled supply/demand can persist if operational needs repeat, but crowding or schedule changes can erase it. Calendar labels do not identify which participant traded. Scheduled macro news differs from monthly seasonality and from a time-of-day liquidity pattern.

**Horizon/data.** Requires the schedule as known at the time, complete eligible dates, timezone/DST handling and executable entry/exit quotes. Daily or monthly seasonal averages cannot be shortened into intraday signal windows.

**Costs, tails and evidence.** Multiple calendar definitions, sample periods and market families create data-mining risk; event gaps and spread widening matter. Ilmanen's figures use long historical monthly data; they are E2 source-reported and not a GoldEdge session effect. See D52, Ch. 25, pp. 681–701 (selective review); ST-029 and Q02.

## Sources and evidence cross-reference

Primary source claims and access scope are recorded in [D52–D60](sources.md#study-008-expected-return-sources). The time-series momentum paper already has an LIT-002 entry at [S08](../research/lit-002/empirical.md#s08), with counterevidence and access limits at [S09](../research/lit-002/empirical.md#s09). The previous encyclopedia sources still govern strategy implementation, validation, cost and risk: [Study 001](study-001.md), [Study 002](study-002.md), [Study 003](study-003.md), [Study 004](study-004.md), [Study 005](study-005.md), [Study 006](study-006.md), and [Study 007](study-007.md).
