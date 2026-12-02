# Retail exploratory discovery results

Both exploratory studies lost money under base and stressed costs and failed their preregistered criteria for prioritizing further qualification. US100 closing demand lost less than its matched active controls. The gold 16/64 EMA direction lagged matched long exposure under both scenarios. Quote-withdrawal recovery is discontinued for its zero eligible signals in PR #97.

The two exploratory plans were frozen at `a4a7996` before return access. The earlier qualification decisions, HYP-002 and HYP-004 remain intact. Discovery data end in 2021. No formal validation, optimization, account access or orders occurred. [Original qualification](RETAIL_DISCOVERY_QUALIFICATION.md)

## Modeled outcomes

| Study and costs | Closed trades | Net USD | Return on $100,000 | Profit factor | Observed drawdown USD |
|---|---:|---:|---:|---:|---:|
| US100 base | 718 | −5,204.44 | −5.20% | 0.836 | 6,043.90 |
| US100 stress | 718 | −13,574.93 | −13.57% | 0.628 | 14,270.21 |
| Gold daily signal base, one ounce | 39 | −358.43 | −0.36% | 0.647 | 569.78 |
| Gold daily signal stress, one ounce | 39 | −1,061.29 | −1.06% | 0.227 | 1,117.51 |

US100 drawdown uses closed-trade equity from the observed-session cohort. Gold drawdown uses sampled daily liquidation equity. Profit factor uses positive and negative closed-trade net P&L. Gold percentages are scaled to the reference balance with only one ounce of exposure.

| Year | US100 closed trades per scenario | US100 base USD | US100 stress USD | Gold closed trades per scenario | Gold base USD | Gold stress USD |
|---|---:|---:|---:|---:|---:|---:|
| 2015 | 20 | −462.77 | −710.72 | 1 | −38.08 | −63.89 |
| 2016 | 4 | +30.38 | −36.31 | 4 | +141.50 | +29.84 |
| 2017 | 0 | 0.00 | 0.00 | 8 | −244.99 | −356.97 |
| 2018 | 100 | −2,027.14 | −3,126.60 | 5 | +20.75 | −91.58 |
| 2019 | 117 | −1,595.59 | −3,302.72 | 4 | +28.74 | −82.37 |
| 2020 | 228 | +1,237.35 | −1,245.01 | 6 | −8.94 | −124.60 |
| 2021 | 249 | −2,386.66 | −5,153.57 | 11 | −257.41 | −371.72 |

The gold annual changes include open positions marked at year-end observations. Annual trade counts use exit dates.

## US100 closing hedge demand

Replayed native bid/ask ticks with feed-order ties, stop triggers on the liquidation side, adverse rounding, slippage, commissions and 250/500 ms latency. The 1,585 ready sessions included 844 stressed-cost rejections, 22 invalid width/range rejections and one midpoint tie. Another 164 scheduled full sessions were outside the cohort. Their missing inputs are retained alongside the 64 closed weekdays and 14 early closes. All 718 entered trades closed within the supplied hour. Both sides lost under both costs. Most trades occurred in 2019–2021.

On the 718 common closed dates the candidate led same-clock long by $2,320.86 base and $1,679.92 stressed. On 713 common closed dates it led opening direction by $1,193.88 and $1,355.80. The opening-direction clocks were available on 1,577 cohort dates. The earlier placebo had clocks on 1,578 dates and was left unscored as planned. Flat earned zero. The preset direction sensitivity retained 656 trades stable to a hypothetical ±10-point shift and still lost $3,744.85 base and $11,434.74 stressed.

The direction uses as-recorded quotes. Historic cash-adjustment and restricted-news applicability are unknown for the cohort. The sensitivity addresses direction near zero and supplies no historical cash reconciliation. The cohort was selected using later service coverage. These results establish neither a continuous account path nor loss-limit compliance. PR #94's overlapping time-only variant remains unrun. [Frozen plan and trial list](../../experiments/retail-us100-exploratory-001.json)

## Gold multiweek trend signal

At 10:30 New York the two EMAs used strictly prior midpoint closes. From 1,797 usable weekday anchors, 20 up-crosses and 19 down-crosses entered at sampled bid/ask quotes. The study skipped 30 unavailable anchors for new decisions and preserved existing positions across them. All crossovers had fill quotes in both cost scenarios and there was no unresolved terminal exposure. One-ounce fees, adverse slippage and spread widening were applied at execution. Illustrative calendar-day carry was $0.10 base and $0.40 stressed per ounce, debiting $227.60 and $910.40 across positions. Base longs earned $133.67 and shorts lost $492.10. Both directions lost under stress.

Matched long earned $428.46 base and lost $274.13 stressed on the same 39 intervals and turnover schedule. This is a preliminary daily-bar direction study with quote-side fills at the daily sampling clock. The intrabar stop, trailing stop, full-period executable equity, dated financing, Swing margin and Prague loss resets remain unassessed. Thirty-nine trades provide limited independent evidence. [Frozen plan and trial list](../../experiments/retail-gold-trend-exploratory-001.json)

## Reproducibility

Private outputs are beneath `local/retail-discovery/` in the primary checkout. Both folders contain trade, day and equity CSVs, a JSON report, a local registry and an equity PNG. Report and CSV hashes were verified after execution.

| Output directory | Attempt | Runtime |
|---|---|---:|
| `us100-exploratory-001` | `690d8e98-6d5c-44a1-b0c4-775f9ab43862` | 117.10 s |
| `gold-trend-exploratory-001` | `b9d9cee8-7aa6-4028-8ad2-9e4730542199` | 7.57 s |

US100 report SHA-256 `9865db7fb7b7f63c985545a06b5ed14c3ed850204de1c1ca9640cfb11738c947`. Gold report SHA-256 `1b2160a42bd48bd093f9bec1ce702d67a63a4a473cfaece942dca90b02adbc62`.

The two attempts used `python -u -m goldedge.retail_exploratory` with `us100` or `gold`, the respective original archive and qualification directories, a fresh output directory and `--confirm-authorized`. Local `python -m unittest discover -s tests -p 'test_retail*.py' -v` passed 21 tests. Local `python -m unittest discover -s tests -v` ran 338 tests with 337 passed and one host symlink skip.
