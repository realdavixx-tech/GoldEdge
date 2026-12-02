# Study 008 — GoldEdge and FTMO applicability

This assessment translates Ilmanen's long-horizon return-source framework into data and risk questions for future GoldEdge work. It selects no strategy, parameter, portfolio weight or hypothesis. No historical directional outcomes or reserved partitions were accessed.

## What this study adds

1. **Ask why a return should exist.** Record whether a claimed edge is compensation for risk, liquidity/insurance supply, behavioral price correction, slow information, institutional constraints, contract cash flow or a combination. Name who may take the other side and what observable evidence would separate the explanations.
2. **Do not collapse return into price direction.** Separate cash income or financing, price change, roll/curve effects, execution costs and tail losses. An expected return premium can be positive over a long holding period and still have negative short-horizon expectancy.
3. **Keep the signal horizon tied to its mechanism.** Monthly trend, annual valuation and overnight currency carry have different data, counterparties and risk transfer from 15-minute to six-hour price moves. A shorter lookback is a new hypothesis about behavior, not a rescaled version of the original premium.
4. **Treat regime and liquidity as two-sided.** A crisis can raise future expected returns and simultaneously make liquidation, spreads, correlation and funding risk worse. The largest apparent premium may coincide with the worst account-path risk.
5. **Use economic rather than indicator diversification.** Different lookbacks, filters or symbols can share one USD, equity beta, volatility, funding or liquidity exposure.

These are knowledge and retrieval improvements, not a change to the frozen research protocol.

## Instrument applicability

| Instrument | Plausible questions for 15-minute–6-hour research | Data already suited to describe the question | What price/quote data cannot establish | Return mechanisms mainly outside this data/horizon |
|---|---|---|---|---|
| XAUUSD | Is a past-only trend, reversal or event-time price response conditionally present after realistic bid/ask execution? Do time-of-day and volatility states change opportunity or cost? | Historical bid/ask ticks, completed bars, UTC/session clock, synchronized EURUSD/US100/US500 quotes, public event times if released as-of | Global gold order flow, COMEX depth/volume, dealer inventory, central-bank physical flows, actual forced selling or hedge intent | Physical-market carry/storage, dated gold futures curve, futures position data, gold-option skew/variance premium |
| EURUSD | Do price dynamics differ around scheduled macro releases or specific liquidity clocks? Do cross-instrument moves add timely information after controlling for common USD/risk exposure? | Bid/ask ticks, bars, synchronized cross-instrument quotes, public event calendar; scheduled times and releases only when their original timestamps/vintages are available | Global interdealer order flow, other dealers' depth, full forward/FX-swap market, true participant positions, causal hedging or stop-flow identification | Matched-horizon interbank forward carry, global FX volatility/options surface, CFTC positions without a separate as-of dataset |
| US100 | Do completed-price trend/reversal/event patterns persist during defined CFD hours after gap, spread and risk constraints? Are returns primarily broad equity beta or incremental timing? | Bid/ask ticks, completed bars, US500/EURUSD/XAUUSD synchronized prices, session clock and public macro-event times | Nasdaq futures volume/depth, constituent-level breadth and point-in-time fundamentals, dealer inventory, actual option-implied crash/correlation premium | Listed index/constituent option skew, correlation/dispersion, dividend/financing basis and exchange futures curve |
| US500 | Do index-price relationships change around scheduled macro events and liquid sessions? Does an apparent edge simply capture broad equity drift? | Bid/ask ticks, completed bars, synchronized cross-instrument prices, session/time-of-day and as-of calendar records | S&P futures depth/volume, constituent breadth, dealer flow, ETF creation/redemption, the index option surface or variance risk price | Option variance/correlation premium, constituent valuation and dividends, futures carry, funding/term premia |

This table states data capability, not a claim that the listed question has an edge. Current symbol specifications, commissions, financing and challenge terms are not verified here. CFD prices are broker-specific contracts. Quote update activity is neither consolidated turnover nor actual fillability; [Study 007](study-007.md) governs quote/fill distinctions.

## Accessible observations and limits

| Observation class | Can support | Cannot support alone |
|---|---|---|
| Historical two-sided quotes and completed bars | Past-only price return, range, volatility proxy, quoted spread and session clock; a reproducible executable-quote simulation under explicitly stated fill assumptions | Who traded, why they traded, market-wide depth, realized order fills, risk premium, market impact or causal temporary price pressure |
| Synchronized CFD prices across the four instruments | Common-move, lead-lag and exposure-control questions after clock alignment; correlations on the same return horizon | Independent return sources, global factor exposures, reliable hedge ratio under stress or constituent/venue flow |
| Time-of-day and public economic calendar | As-of clock stratification and scheduled-event windows; later an event study if release and consensus vintages are legally and temporally available | Macro surprise without the contemporaneous forecast; predictable direction or event trading profitability |
| Public positioning or options information obtained separately | A point-in-time, delayed proxy for specific populations or option-implied risk, if data rights, timestamps and definitions are confirmed | Complete global positions, real-time forced flow or fills; absence of a proxy is not evidence that a flow is absent |
| Exchange futures curves, exchange trades/depth, order flow, dealer RFQ, institutional fills or point-in-time fundamentals | Contract-specific curve, liquidity, hedge-flow, option-risk and valuation mechanisms when sourced with proper timestamps and rights | None of these inputs are inferred from broker tick volume or reconstructed from candles |

Do not access a reserved partition to fill a knowledge gap. Any future data addition needs its own permission, point-in-time specification and approved research design.

## Intraday transfer screen

| Mechanism | Short-horizon transfer judgment | Main reason |
|---|---|---|
| Time-series momentum/trend | Mechanism to be independently justified; long-run evidence does not transfer directly | Ilmanen/MOP evidence is principally multi-month futures/forward behavior. Intraday return persistence could instead reflect news, order flow, session liquidity or inventory and requires a different rationale. |
| Reversal/value convergence | Separate short-horizon microstructure mechanism only | Long-run valuation anchors, multi-month reversals and short-lived quote bounce have different causes, data and costs. |
| FX carry and curve carry | Generally mismatched to an intraday directional premise | Carry accrues over overnight-to-long horizons; the CFD financing/forward basis is not established by spot quotes. |
| Volatility/correlation/skew premium | Not transferable to a directional CFD rule without options and hedging | Option sellers earn nonlinear insurance premia and bear gap/tail exposure; a CFD price volatility measure is not an option premium. |
| Liquidity provision | Potentially relevant as a cost/execution mechanism, but not a proven directional return | Spread capture needs passive fills, adverse-selection, inventory and queue data. Broker quotes alone do not measure earned spread or realized fill cost. |
| Public-event response | Could be studied as an intraday mechanism if precisely timed and registered later | Public event times are accessible; reliable surprise, information arrival, latency and quote-side execution require as-of inputs and independent validation. No event candidate is selected here. |
| Calendar/seasonality | Mechanism-specific, not transferable by calendar-label analogy | Monthly asset seasonality does not imply a same-day session effect; many clock choices multiply the research family. |
| Crowding/forced selling | Useful stress and counterparty hypothesis, usually not identified from price alone | Price, volatility and spread can co-move without observing leverage, margin call, redemption, positions or dealer liquidity. |

## FTMO path-dependent interpretation

FTMO-style challenge and funded account objectives depend on the sequence of gains and losses and on account-specific intraday and total loss rules. An unconditional long-run expected return or attractive average Sharpe does not tell us whether the strategy reaches a target before a loss boundary, whether it experiences clustered losses, or whether the strategy can survive an intraday mark-to-market trough. Do not estimate challenge pass probabilities without a separately frozen, empirically supported path model.

- **Risk-premium strategies can be poor evaluation paths.** Carry, short volatility and illiquidity premia can collect modest gains until a sharp, correlated loss. A high long-run average does not protect an evaluation from its worst day.
- **Rare positive-tail strategies can miss the evaluation window.** A system whose edge relies on a few extreme trends may have long flat periods and losing streaks before the large winners. Its long-horizon diversification value need not help within a finite challenge.
- **Frequent small opportunities are not automatically safer.** High turnover raises costs, exposure and the number of chances to breach. If return estimates are small versus spread and execution uncertainty, a narrow account loss budget can remove the expected advantage.
- **Correlated positions share one path risk.** Simultaneous US100 and US500 exposure, or EURUSD and gold exposures to a common USD/risk state, can increase daily drawdown together. Different tickers do not create independent recovery capital.
- **Drawdown limits change the relevant objective.** Evaluate net executable return, daily worst mark, total drawdown, tail loss, consecutive losing days, time-to-target and unresolved paths separately. Use the account rules in force for the eventual research/design; do not infer suitability from portfolio-level long-run volatility alone.

Study 003's volatility-normalized sizing and Study 007's cost ontology remain useful, but neither turns a long-run premium into an account-suitable intraday strategy. GoldEdge's frozen protocol and current account-risk gates remain authoritative.

## Distinct return sources for Astra's later five-strategy assignment

During the future discovery assignment, Astra should retrieve a different mechanism card for every proposed strategy and fill in: participant/counterparty, why expected return may be accepted, measurable causal distinction, horizon, instrument contract, required data, net costs, tail shape and a disconfirming condition. Five indicator variants do not meet that standard. Five instruments may still share equity beta, USD, volatility, growth, liquidity or funding exposure.

Do not select five sources from this study by historical attractiveness. Establish source distinction conceptually first; if later research is authorized, evaluate synchronized executable return paths, source overlap, stressed correlation, costs and account-path losses. Each discovered mechanism still needs a frozen experiment with family-wide multiplicity accounting, realistic quotes/costs, chronological validation and an independently defined FTMO objective.

### Retrieval set for future strategy discovery

1. Start with the [REM mechanism matrix](study-008-mechanism-matrix.md), then retrieve the matching existing ST family rather than create a duplicate.
2. For participant incentives and price formation, reread the relevant [Harris Study 001](study-001.md) section and MC-013–016.
3. For strategy construction and horizon limits, retrieve [Chan Study 002](study-002.md), [Carver Study 003](study-003.md) and [Kaufman Study 006](study-006.md).
4. For claim testing, search selection and out-of-sample controls, retrieve [Aronson Study 004](study-004.md), [Pardo Study 005](study-005.md) and the frozen [research protocol](../RESEARCH.md).
5. For executable cost evidence, retrieve [Kissell Study 007](study-007.md), its [cost matrix](study-007-cost-matrix.md) and its CFD applicability gap assessment.
6. Preserve every negative or ambiguous source and compare against LIT-002 evidence; a published asset premium is not a GoldEdge candidate decision.

## Research integrity record

No directional data, returns, feature calculations, backtests, parameter searches or hypotheses were run or reopened. HYP-002 and HYP-004 remain rejected and closed. No reserved data, frozen protocols, execution-cost assumptions, broker workflows or acquisition workers were touched. No strategies, weights or FTMO pass odds are claimed.
