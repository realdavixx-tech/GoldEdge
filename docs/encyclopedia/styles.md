# Trading styles, holding clocks and trade management

Holding horizon is independent of rationale. The same signal can be used as an entry, a portfolio tilt or an exit. Interpret each variant at the horizon over which its owner bears exposure.

| ID / style | Typical use and economics | Necessary record and principal failure |
|---|---|---|
| TS-001 · Scalping | Seconds to minutes. A taker needs price movement larger than crossing plus latency. A maker seeks spread while bearing inventory and adverse-selection risk. | Event order, quote depth, fees/rebates, cancels, partial fills. A mid-price win or touch-only fill can reverse the sign. See ST-019/020. |
| TS-002 · Day trading | Session open, fix, news, auction or clock-based exit; actual holding may be seconds to hours. | Venue hours/DST, halts, spread changes and genuine end-of-day liquidity. A position which cannot exit is still risk. Session close for stocks is distinct from midnight on crypto. ST-004/018/029. |
| TS-003 · Swing trading | Multi-session moves, pullbacks, range breakouts or relative value. Fewer rebalance decisions, more overnight risk. | Gap through a stop, weekend funding, short recalls and correlated positions matter. Report calendar exposure as well as bar counts. ST-003/007/023. |
| TS-004 · Position trading | Weeks to years, driven by valuation, risk premia, fundamentals or long trends. | Dated financial releases, dividends, roll/carry costs, borrow, structural breaks and few independent cycles. A large tick count does not increase independent macro episodes. ST-022/024/025. |
| TS-005 · Discretionary to systematic | A trader may recognize contextual setups more richly than a written rule. Record feature availability, blind independent labels, agreement rates and the action taken on disagreement. | A left/right swing pivot labeled at the extremum actually requires future observations. Timestamp at confirmation. Record rejected setups as well as attractive charts. S01–03. |
| TS-006 · Fundamental and macro | Decompose outcomes into forecast versus consensus, release revisions, policy reaction, unexpected discount rate changes and exposure to the numeraire. Macro “good news” can raise either growth or discount rates. | Futures/FX/stock responses can have opposite signs. Freeze information set, scenario, instrument expression and horizon separately. Market response at release does not establish an implementable delayed trade. L2 S01–03, D12/D18. |

### TS-007 · Exit choices alter the estimand

A time exit asks whether a signal adds return over a stated exposure window. A target truncates favorable tails. A fixed stop truncates *intended* risk but gaps or limit moves can take realized loss beyond it. A trailing stop depends on the observed path and update order. Signal decay exits add prediction and turnover. Scaling out changes total exposure and payoff skew. Entry and exit parameters belong to the same search family. Compare the original entry against fixed-horizon and exposure-matched exit policies one change at a time. [SEC stop-order bulletin](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins-15)

### TS-008 · Worked trade accounting

Hypothetical stock purchase at the ask 50.02 and sale at the bid 50.05 earns 0.03 per share before explicit charges. On 100 shares that is $3. A $1 fee on each order leaves $1. If the decision midpoints moved from 50.00 to 50.07, the $4 shortfall versus midpoint already includes the entry/exit price difference; charging the same spread a second time would understate P&L. A broker minimum commission means doubling size need not double the all-in cost per share. At larger size depth and impact can increase it.

### TS-009 · Classical chart analysis

Distinguish trend, support/resistance, congestion and volume confirmation in classical chart reading. Approximate a trend by successive confirmed highs/lows or a predeclared regression slope; these definitions produce different dates. Define a double top by two confirmed peaks within a volatility-scaled tolerance, minimum separation, intervening reaction low and later neckline break. A pennant or triangle needs measurable converging slopes plus an endpoint known before breakout. Record every rejected formation. Lo et al.'s tests concern particular pattern encodings and conditional distributions. Marshall et al.'s OHLC candlestick tests supply a distinctly less favorable comparison. [Evidence records S01–03](sources.md)
