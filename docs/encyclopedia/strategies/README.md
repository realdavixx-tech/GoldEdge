# Strategy catalog

| Question | Entries |
|---|---|
| What does a price chart rule actually trigger on? | [ST-001–012 · price, trend and range](price.md) |
| Which so-called imbalances use candles, executed trades, displayed orders or a profile? | [ST-013–020 · auction and order flow](auction.md) |
| How do relative value, factors, macro, carry and calendar strategies earn or lose money? | [ST-021–030 · relative and fundamental strategies](relative.md) |
| Which payoffs, hedges and sizing overlays change the distribution of returns? | [ST-031–036 · derivatives and portfolio overlays](derivatives.md) |
| How do prediction, rebalancing, state models and portfolio hedges change positions? | [ST-037–042 · systematic portfolios](systematic.md) |
| How are event gaps or adaptive intraday breakouts constructed and bounded? | [ST-043–044 · Kaufman study extensions](price.md#st-043) · [Study 006 matrix](../study-006.md#strategy-knowledge-matrix) |

**Shared fields.** Each ID describes a family, an observable example, expected use, data, possible horizons, exit, automation, costs and strongest available empirical or theoretical comparison. All numbers in proposed rules are illustrative design choices or named industry conventions, never validated GoldEdge settings. Each falsification question is an example for a future researcher. There is no prioritization or registration. A local negative result belongs to its own tested instrument, clock, size and protocol. E2 claims about a related paper do not raise an example rule beyond E0.

**Default order semantics.** A completed bar signal is known only after its last input arrives. Unless an entry says otherwise, first eligible quote after decision and stated latency, buy ask/sell bid. A price level is a trigger; crossing does not give the historical level as a fill. Define a time limit and what happens to live risk when the exit quote is missing. Specify sizing, capital, commission, slippage, taxes where applicable, carry, partial fills and short constraints. Short and long legs need separately available quotes. A live short needs available borrow where required. Exposure and leverage are shared at portfolio level.

**Test semantics.** Publish exact definitions before looking at outcomes. Account for all direction, horizon, indicator, universe and exit alternatives. A label such as “smart money” is vocabulary until the identity or activity of market participants is actually measured. Absence of a qualifying study here means unverified in this library. It does not mean the proposition has been proved impossible. See [evidence ledger](../evidence.md).
