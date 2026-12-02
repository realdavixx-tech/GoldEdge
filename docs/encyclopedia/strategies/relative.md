# Risk premia, relative value and fundamental strategies

[Catalog conventions](README.md) govern availability, entry timing, sizing, exits and evidence. Each rule below is one reproducible example of a family. Controls and empirical boundaries are part of the entry.

<a id="st-021"></a>

### ST-021 · Cross-sectional momentum / relative strength ranking

**Idea and practitioner use.** Relative winners may underreact to information or carry common factor risks. Unlike own-price momentum, a loser can rise in absolute terms.

**Observable rule.** Point-in-time universe, rank total returns over last 12 completed months excluding most recent month. Equal-weight top and bottom deciles; rebalance monthly. Long-short, or specify long-only as separate mandate.

**Management.** Exit on rank rebalance, delisting or buy-in; account for overlapping cohorts, borrow and cash. Control sector, beta and size intentionally.

**Market, implementation and failure.** Diversified equities, futures or liquid crypto universes. Daily/monthly adjusted returns, memberships and borrow. Automatable. Sharp rebounds, crowding, microcaps and delisted omissions distort results.

**Evidence and falsification.** S04 supports historical intermediate-horizon US equity momentum. L2 S09 addresses own-return momentum, not a refutation of ranks. E0 for proposed specification. Compare to matched sector/size/beta ranks with full short and turnover costs.

**Chan Study 002.** A cited 12-month winner/loser rank held for 25 days suffered a sharp reversal in 2008-09. Overlapping daily cohorts do not create independent evidence. Require point-in-time membership, next-price execution, turnover/borrow costs and a declared market-risk model. Chan-reported returns are historical illustrations, not current or GoldEdge evidence ([D34](../sources.md#d34), ch. 6, printed pp. 145-148).

<a id="st-022"></a>

### ST-022 · Time-series momentum / absolute momentum

**Idea and practitioner use.** Trend participation or delayed adjustment may sustain an instrument's own excess-return sign; drift alone can produce a long signal.

**Observable rule.** At month end use sign of trailing 12-month excess return; hold one month, size by fixed risk estimated from past data. Distinguish spot appreciation, excess return and rolled futures P&L.

**Management.** Exit on rebalance. Run fixed unit-size counterpart to isolate risk scaling. Charge financing, rolls and changes in exposure.

**Market, implementation and failure.** Futures across commodities, FX, rates and equity indices; position horizon weeks/months. Automatable. Few trends per asset, correlated reversals and financing can overwhelm benefit.

**Evidence and falsification.** L2 S08 supports diversified historical framework, S09 contests incremental value versus historical mean. Test against same-risk unconditional sign; never attribute diversification return to single-market forecasting.

**Chan Study 002.** A simple signal is the sign of a trailing return, held for a chosen horizon; for futures, total return includes both spot movement and roll return. Persistence in the sign of the futures curve slope can be a rationale, but the corn example shows carry magnitude alone is insufficient. Reported trend and drawdown results vary by contract and period; few independent episodes and post-crisis crashes matter ([D34](../sources.md#d34), chs. 5-6, printed pp. 116-122, 138-141).

**Carver Study 003.** A daily EWMAC forecast is the fast-minus-slow EWMA of price, divided by recent daily price-change SD in price units and multiplied by a scale chosen to put the rule near a common mean-absolute forecast. His 2:8 through 64:256 windows are a futures example, not intraday CFD defaults. Trend following can accept frequent small losses for occasional persistent moves; it can fail in choppy reversals and is sensitive to turnover. His rationale is a practitioner hypothesis, not a local expectancy claim ([D35](../sources.md#d35), ch. 7, pp. 119–124; App. B, pp. 282–284).

<a id="st-023"></a>

### ST-023 · Pairs trading / statistical convergence

**Idea and practitioner use.** Relative mispricing of related cash flows may close; similar price paths alone cannot establish an anchor.

**Observable rule.** Fit log A=α+β log B on training only, z-standardize residual on prior observations. Short rich/long cheap at z>2, inverse z<−2. Hedge dollar exposures in ratio β, respecting contract units.

**Management.** Exit around z=0 or a fixed time/structural-break stop. Freeze hedge update schedule. Simulate asynchronous legs, borrow recalls and failed hedge.

**Market, implementation and failure.** Stocks, ETFs, futures curves or linked crypto venues. Two synchronized executable books, adjustments, borrow and carry. Automatable. High correlation does not imply stationary spread; tail losses under structural break.

**Evidence and falsification.** L2 S10–11 distance-pair evidence and cost counterevidence; [D17](../sources.md#d17) theory for cointegration, different estimators. Compare to economically matched placebo pairs; include every searched pair.

**Economic and financing test.** Identify why the basis should converge and who can fund both legs while it widens. A linked settlement can bound the terminal basis under its specified contract terms. A statistical hedge can lose that anchor. Mark both legs and reserve cash for leg mismatch, collateral calls, carry and a forced exit before convergence. Label market observations and any simulated cost or risk outcome separately. [Harris §§17.3–17.5](../study-001.md#liquidity-supply-and-convergence--chapters-1520)

**Chan Study 002.** Cointegration diagnostics do not establish executable convergence. A currency hedge vector must represent capital exposure in comparable quote units, realized P&L must be converted consistently, and overnight rollover must enter excess return. Hedge and spread relations can break with physical, funding or information regimes; Chan explicitly shows that stationarity of an underlying index need not transfer to its futures ([D34](../sources.md#d34), chs. 2, 5, printed pp. 47-55, 108-115, 122-131).

**Carver Study 003.** Relative-value and carry returns can have negative skew: small regular gains may be compensation for rare relation breaks or liquidity/funding shocks. Carver's generalized framework can size a mean-reversion forecast, but his trend-following stop, skew assumptions and return expectations are not a default exit or risk model for a convergence trade. Define the anchor, maximum holding time and break condition separately ([D35](../sources.md#d35), ch. 2, pp. 36–45; ch. 9, pp. 139–147; [Study 003](../study-003.md)).

**Study 012.** A stable spread can narrow solely because its hedge leg moves. Estimate each leg's response after the decision separately, and compare the net standalone target to a costed and concurrently marked pair. Chan Ex. 3.6 illustrates why backtest return weights must be reconciled with hedge sizing. CJP separates distinct entry and exit decisions. [One-leg comparison and executable pair](../study-012-strategy-cards.md#ge-s012-01) · [Separate entry and liquidation](../study-012-strategy-cards.md#ge-s012-04) · [Mixed independent results](../study-012.md#independent-evidence).

<a id="st-024"></a>

### ST-024 · Value tilt / fundamental relative value

**Idea and practitioner use.** Cheap cash flows may compensate for distress or correct overly pessimistic beliefs. Book value can mismeasure intangible-heavy firms.

**Observable rule.** On a dated filing's publication, compute book-to-market with available accounting and price series. Rank eligible positive-book firms within sector; buy top quintile at next fixed rebalance versus sector benchmark.

**Management.** Exit at next quarterly ranking, delisting or mandatory action. Account for dividends, distressed exits and turnover. Short sleeve optional as a separate strategy.

**Market, implementation and failure.** Listed stocks, months/years. Filing timestamps, revisions, delistings, currency and share-class mappings required. Automatable. Value traps, reporting lag and hard-to-borrow glamour names challenge implementations.

**Evidence and falsification.** [D11](../sources.md#d11) defines a related factor, [D12](../sources.md#d12) distinguishes DCF and multiples. Neither validates this screen. Compare sector/beta/size-matched portfolio and account for unavailable filings. E0.

<a id="st-025"></a>

### ST-025 · Commodity curve carry / backwardation tilt

**Idea and practitioner use.** Scarce inventory can make immediate delivery more valuable; compensation to hold price risk may vary with inventory. Curve slope alone does not lock a return.

**Observable rule.** For matching grades and expiries compute c=ln(Fnear/Ffar)/(Tfar−Tnear) in years on positive prices. Rank commodities by c each month excluding near-delivery window. Hold specified futures with dated roll schedule.

**Management.** Rebalance ranks, roll predeclared date, close before delivery restrictions. P&L follows held contract plus collateral, not back-adjustment jumps.

**Market, implementation and failure.** Energy, metals and agricultural futures; weeks/months. Contract chain, expiries, seasonality and fees. Automatable. Delivery squeezes, negative prices, seasonality and liquidity migrations can break rank.

**Evidence and falsification.** S05 inventory and convenience-yield evidence; rejects simple position-pressure explanation. [D13](../sources.md#d13) curve definitions. Test against season/sector-matched exposure with realizable roll and collateral returns. E0 for portfolio.

**Chan Study 002.** Under the simplified cost-of-carry model, `F(t,T)=S(t) exp(gamma*(t-T))`; held-futures total return separates into spot and roll components. Backwardation is positive roll under this convention and contango negative, but neither a curve label nor a back-adjusted series is realized P&L. Delivery, seasonal curve shape, roll schedule, collateral and both-leg liquidity determine the tradable outcome ([D34](../sources.md#d34), ch. 5, printed pp. 116-126).

**Carver Study 003.** Carry is a forecast of the annualized return implied by financing or a futures curve if the relevant spot/nearby price stays unchanged, divided by annualized price volatility and scaled; equity CFD, FX, spread-bet and futures inputs differ. It should not be read as a directional spot forecast. A steady-looking carry stream can carry crash, funding, delivery or basis-break risk. Broker CFD swaps and dividend adjustments are contract-specific and cannot be substituted with generic rates or futures curve values ([D35](../sources.md#d35), ch. 7, pp. 121–124; App. B, pp. 285–288).

<a id="st-026"></a>

### ST-026 · FX carry / forward premium

**Idea and practitioner use.** Holding the higher-yielding currency earns a differential while exposed to devaluation and funding shocks. Covered parity relates forwards to funding; it does not make an unhedged position riskless.

**Observable rule.** Quote domestic currency per unit foreign. If forward F<S, buying foreign forward at F offers positive carry if spot stays unchanged. Rank annualized ln(S/F) at common tenor; long high and short low ranks.

**Management.** Close or roll at specified maturity; net forward points, two-sided pricing and collateral in base currency. Track nonlinear portfolio losses in funding squeezes.

**Market, implementation and failure.** Deliverable FX forwards and NDFs, weeks/months. Need dated spot, curves/forwards, calendars and fixing terms. Automatable. CFD swaps are a separate broker contract. Crowded positions unwind jointly.

**Evidence and falsification.** [D18](../sources.md#d18) parity identity under assumptions; E0 for rankings. Distinguish covered arbitrage from currency exposure. Compare to same USD/funding beta benchmark, stress correlated depreciation.

**Chan Study 002.** A long B/Q currency position earns the price return plus the base-minus-quote funding differential under the stated convention. Weekend/holiday settlement multipliers matter. Broker CFD swaps and account-currency conversion are contract-specific and cannot be inferred from interbank rates or generic FX spot data; include actual financing before calling a return excess ([D34](../sources.md#d34), ch. 5, printed pp. 108-115).

<a id="st-027"></a>

### ST-027 · Crypto funding basis / cash-and-carry

**Idea and practitioner use.** Perpetual premiums can transfer funding from longs to shorts. A trader offsetting spot delta still bears venue and collateral risk.

**Observable rule.** For a linear perp example, when *currently announced* next funding receipt exceeds frozen financing, borrow, fees and exit buffer, buy q spot and sell q perp on executable quotes. Forecast later rates separately.

**Management.** Close both legs at fixed horizon or convergence; update actual funding, haircut and margin path. Inverse contracts need a different hedge and collateral model.

**Market, implementation and failure.** 24/7 crypto, hours/days. Two tradable books, perp rules and settlement clock. Automatable with reconciliation. Rates can flip; legs may liquidate or venue may freeze withdrawals.

**Evidence and falsification.** [D19](../sources.md#d19) verifies one exchange's inverse contract mechanics only. No uniform effective funding yield. Compare with fully funded cash at matched collateral, include negative funding, liquidation and failed transfer. E0.

<a id="st-028"></a>

### ST-028 · Event surprise / news drift

**Idea and practitioner use.** Information not yet in expectations can change discounted cash flows or policy exposure. The released value alone omits the expectation.

**Observable rule.** General example: sign of first public earnings minus point-in-time median forecast; buy after a predetermined delivery delay on positive surprise, short on negative. Normalize by past forecast-error dispersion if defined.

**Management.** Exit after fixed session/day horizon. Never credit return between pre-release price and first achievable post-release fill. Include halted names and unresolved exits.

**Market, implementation and failure.** Equities/ADRs, FX, rates, commodities and options with asset-specific release variables and sign models. Timestamps, first prints, consensus vintages and quotes. Automatable conditionally. Co-releases, revision leakage and spread jumps.

**Evidence and falsification.** L2 S01–03 establish selected announcement responses on other instruments, not a universal delayed earnings edge. Compare matched event-time exposure and randomized surprise labels within comparable event classes. E0.

**Chan Study 002.** The PEAD example uses only announcements timestamped after the prior close and before the next open, then trades the open-to-close reaction when the overnight gap exceeds a prior 90-day volatility threshold. Its short 2011-12 sample, partly forward-informed position normalization, event feed and open-fill assumption limit inference. News drift can shorten as information is incorporated faster; all event times and first executable quotes must be preserved ([D34](../sources.md#d34), ch. 7, printed pp. 158-163).

<a id="st-029"></a>

### ST-029 · Calendar / turn-of-month exposure

**Idea and practitioner use.** Pension flows, benchmark rebalancing and liquidity demand can be scheduled. Calendar patterns can also arise from searching many clocks.

**Observable rule.** Hold index exposure from last tradable close before final business day to first executable exit after third business day, using known exchange holidays. Fix entry auction submission before cutoff.

**Management.** Exit specified session even if it gaps. Include overnight risk and financing. Compare identical number and weekdays of invested sessions.

**Market, implementation and failure.** Listed indices or equity futures, monthly cadence. Calendar, futures roll and auction quotes. Automatable. Rule variation across markets and decades creates severe multiplicity.

**Evidence and falsification.** Q02 historical calendar-snooping work, L2 S05 distinct fixing evidence. Kaufman documents physical harvest, storage and carry as a mechanism-specific source of commodity seasonality, not a generic month effect (D45, Ch. 10, pp. 404, 428). Test against matched non-month-end windows and adjust for all schedules. E0 exact window.

<a id="st-030"></a>

### ST-030 · Intermarket residual / macro relative value

**Idea and practitioner use.** An economic linkage such as producer equity to commodity prices may transmit information or simply load on common USD and growth shocks.

**Observable rule.** Estimate historical training-only hedge β against commodity futures and broad equity factor. After a predeclared contemporaneously known commodity shock, measure producer's *lagged* residual and trade only next fresh quote on a fixed contrast.

**Management.** Exit on fixed horizon; hedge matched beta with synchronized fills. Include futures carry, equity borrow and FX conversion.

**Market, implementation and failure.** Commodity producers, FX proxies, indices, hours to weeks. Synchronized venues, calendars, total returns. Automatable. Non-overlapping hours, changing hedging policies, exchange closures create phantom leads.

**Evidence and falsification.** L2 S04/S18 venue leadership studies are adjacent evidence only. Compare to common-factor-only forecasts with clock shifts and first genuinely tradable follower price. E0.

**Chan Study 002.** Economic resemblance is not a stationary hedge: changing supply, pipelines and geopolitics shifted crude-oil relationships in the cited period. An XLE/USO curve proxy is exposed to producer-equity risk, while a post-2008 VX/ES residual uses normalized contract point values and one selected regime. Synchronize venues and model curve, carry and regime shifts; both are historical author examples, not current relative-value evidence ([D34](../sources.md#d34), chs. 5-6, printed pp. 128-145).

## Study 008 expected-return links to existing strategy families

Study 008 adds economic interpretations and limits to existing entries; it does not create, rank or validate a new strategy. [ST-022 trend/momentum](#st-022) should be read alongside the long-horizon evidence and horizon warning in [REM-003](../study-008-mechanism-matrix.md#rem-003). [ST-024 value](#st-024) maps to [REM-002](../study-008-mechanism-matrix.md#rem-002), where distress and bad-state risk compete with behavioral convergence. [ST-025 commodity curve carry](#st-025) maps to [REM-005](../study-008-mechanism-matrix.md#rem-005), separating curve/roll mechanics from a spot CFD. [ST-026 FX carry](#st-026) maps to [REM-004](../study-008-mechanism-matrix.md#rem-004), including negative-skew/funding risk and the distinction between forward differential and broker swap. Momentum, value and carry returns should also be checked for overlapping risk and bad-state dependence before claiming portfolio diversification ([D59](../sources.md#d59), [RK-012](../risk.md#rk-012)).

## Study 010 implementation links

[Relative momentum](../study-010-strategy-cards.md#ge-s010-19) extends ST-021 with a normalised peer index and ordinary outright sizing. Carver's [spread and triplet rules](../study-010-strategy-cards.md#ge-s010-28) trade trend or carry in a synthetic multi-leg price. This differs from ST-023's stationary-spread convergence. The [calendar trading card](../study-010-strategy-cards.md#ge-s010-30) routes to same-underlying expiry slope and curvature. [FX and equity leg economics](../study-010-applicability.md#one-target-two-leg-residual-and-three-leg-package) explains what would need to be established for venue and account transfer.

## Study 011 intermarket implementation links

[Laïdi Study 011](../study-011.md) distinguishes joint USD/equity exposure, delayed information and residual convergence. Its [late equity-to-yen card](../study-011-strategy-cards.md#ge-s011-03) gives a stage-gated ST-030 application. [Relative rates](../study-011-strategy-cards.md#ge-s011-05) and [equity hedge timing](../study-011-strategy-cards.md#ge-s011-08) improve causal controls for ST-028 and ST-029. A peer can supply information while only the target instrument is traded. An economic spread requires both legs' execution and an anchor.
