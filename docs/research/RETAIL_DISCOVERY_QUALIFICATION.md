# Retail discovery qualification · 3 December 2026

The three PR #95 strategies reached their first discovery gate in the requested order. Gold recovery had zero eligible signals. US100 closing demand and gold trend remain blocked by missing inputs. No strategy entered outcome replay. Net profitability, statistical edge, robustness and FTMO account suitability remain unassessed.

The two intraday rules overlap the time-only variants in [PR #94](https://github.com/realdavixx-tech/GoldEdge/pull/94), which is still open. Count both variants of each mechanism in research history. None of the four variants produced a return in this assignment. Gold recovery adopted the overlapping design's necessary sample floors of 200 potential fills, 50 per side and candidates in all seven years. No thresholds were changed after qualification. HYP-002 and HYP-004 retain their closed decisions. Every audit was restricted to 2015–2021.

## Results

| Year | Gold recovery candidates / weekdays | US100 required clocks and range / full sessions | Gold 10:30 anchors / weekdays |
|---|---:|---:|---:|
| 2015 | 0 / 261 | 144 / 250 | 252 / 261 |
| 2016 | 0 / 261 | 229 / 251 | 258 / 261 |
| 2017 | 0 / 260 | 243 / 249 | 255 / 260 |
| 2018 | 0 / 261 | 224 / 248 | 258 / 261 |
| 2019 | 0 / 261 | 246 / 249 | 257 / 261 |
| 2020 | 0 / 262 | 249 / 251 | 259 / 262 |
| 2021 | 0 / 261 | 250 / 251 | 258 / 261 |
| **Total** | **0 / 1,827** | **1,585 / 1,749** | **1,797 / 1,827** |

- **XAUUSD quote-withdrawal recovery.** The 14,413,586 formation quotes reconciled to ORB-COV-001 timing. Of 1,800 timing-ready days, 813 had no qualifying one-sided expansion, 981 failed width restoration, four failed displacement and two failed the frozen stressed friction screen. This is a feasibility failure for the specified feed and rule before news, size, matching or fill constraints. There is no sample for a return or power estimate. [Registered QA plan](../../experiments/retail-gold-recovery-qa-001.json)
- **US100 closing hedge demand.** Verified 1,748 last-hour sources, 1,728 strict prior-session close observations and 1,608 usable prior-20-session median ranges. The 1,585 jointly ready dates also had a current decision mark, coverage of the final half-hour and an exit service proxy. The QA uses the current half-hour range only to diagnose observed path coverage. Production entry may use only the preceding 20 full-session ranges. The calendar follows regular equities holiday rules and dated exceptions. The USD news mask, dated CFD dividend/cash adjustments and control-window qualification remain open. The provider publishes adjustment conventions and a projected schedule. Historical terms or absence of adjustments on candidate dates could not be established. The frozen broader qualification remains inconclusive at 989/1,826 sessions. [Registered QA plan](../../experiments/retail-us100-cash-qa-001.json) · [Nasdaq holiday schedule](https://www.nasdaqtrader.com/TraderNews.aspx?id=dn2015-08) · [Nasdaq mourning closure](https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2018-98) · [Nasdaq 2021 calendar](https://www.nasdaqtrader.com/content/technicalsupport/2021tradingcalendar.pdf) · [Dukascopy adjustment policy](https://www.dukascopy.com/swiss/english/marketwatch/calendars/cfd-dividends-adjustment-calendar/) · [FTMO news schedule policy](https://ftmo.com/en/faq/can-i-trade-news/)
- **XAUUSD multiweek trend.** The prior gap audit still leaves 5,056 intraday and 132 cross-UTC-day gaps with more than 60 seconds outside the provisional closure calendar. Of 365 long gaps overlapping provisional weekend closures, 124 have more than 60 seconds of residual open time. Sixteen missing UTC dates intersect provisional open time. The timestamp scan found a strictly prior quote within ten seconds at 103 of 2,557 Prague midnights, a denominator that includes scheduled closures. The age and first subsequent quote are recorded. An executable price remains unknown during a gap, and a later quote cannot serve as the earlier reset mark. Full holding-period and daily-bar coverage, dated long/short multi-night financing and Swing margin remain unqualified. Public rollover mechanics and current terms do not establish dated tariffs for discovery. [Registered QA plan](../../experiments/retail-gold-trend-qa-001.json) · [Dukascopy rollover mechanics](https://wiki.dukascopy.com/en/forex-cfds/account-management/rollovers/) · [FTMO margin and rollover update](https://ftmo.com/en/blog/trading-updates/trading-update-2-feb-2026/)

The existing archive inventory binds 299,464,400 XAUUSD ticks, 291,196,962 US100 ticks and 105,766,428 combined EURUSD, GBPUSD and USDJPY ticks. Gold used the verified Parquet archive. US100 used verified local native and BI5 bytes because complete-session Parquet omits years with useful cash-close data. The FX inventory was located and is outside the three selected strategies. No provider download or broker connection was used. Earnings and Treasury auctions remain deferred. [Parent qualification](DISCOVERY_DATA_QUALIFICATION.md)

## Local evidence and verification

All directories below are relative to the primary checkout's `local/retail-discovery/`. Each contains a private report and registry. Plan, code and input digests are recorded in the reports. Report digests were independently reconciled against the completed registry records.

| Directory | Attempt | Freeze commit | Audit time |
|---|---|---|---:|
| `gold-recovery-qa-001` | `7ef47355-b6f6-4a64-a09e-3a3afc56305a` | `82260e6` | 62.50 s |
| `us100-cash-qa-001` | `2edc7908-caf5-4acc-98aa-6b534af162eb` | `60a1484` | 17.87 s |
| `gold-trend-qa-001` | `0e0ce72d-c57c-4a71-b0e5-489cda17103e` | `77df81a` | 10.02 s |

The gold recovery audit retains a hash-bound SQLite checkpoint. US100 retains individual session rows, including missing inputs and range history. Gold trend retains per-day anchor and reset ages plus the bound source gap inventory. These are qualification artifacts. No order ledger, equity record or performance chart exists.

PR #96 merged with passing [Windows CI](https://github.com/realdavixx-tech/GoldEdge/actions/runs/46991424155/job/143859142336) and [Ubuntu CI](https://github.com/realdavixx-tech/GoldEdge/actions/runs/46991424155/job/143859142844). Locally, `python -m unittest discover -s tests -p 'test_retail*.py' -v` passed 17 tests. `python -m unittest discover -s tests -v` ran 334 tests, with 333 passed and one skipped. Reference and cached bracket snapshots and event streams matched under invented base and stressed quotes for both directions, including stops, targets, delayed exits, expiry and unresolved exposure. Chronological account-risk integration and historical equivalence remain unverified.
