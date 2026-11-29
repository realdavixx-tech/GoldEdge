# GoldEdge Research Index
Last review 2026-11-29. Start at [MASTER_KNOWLEDGE.md](MASTER_KNOWLEDGE.md). Detailed reports are canonical; local private paths are relative to repo, not uploaded. E-levels and entry fields: [policy](docs/KNOWLEDGE_POLICY.md).

## Market intelligence
Entries GE-MKT-001–007 descriptive E3 operator-reported; GE-MKT-008 negative E3 directional discovery. No independent confirmation or demonstrated profitable strategy. FTMO suitability inconclusive, deployment not approved.

- **GE-MKT-001 — instrument selection.** GOLD-001, 102/112 qualified hours, all 8 strata pass on XAUUSD 2015–2021. MARKET-003 common cross-market comparison inconclusive. Source [Phase 0](docs/PHASE_0_RESULTS.md), [journal](RESEARCH_JOURNAL.md), [protocol](experiments/gold001.json). Data coverage not expected return. No validated market superiority.
- **GE-MKT-002 — short-horizon reversal.** BEHAV-001, attempt f1a402ad-20b5-4db2-b0f4-e5ce0e2f4717, report at local/behav-001/results/<attempt>/report.json; operator reported registry hash match. 2015–2021 XAUUSD, UTC aligned nonoverlapping midpoint log returns, latest strictly prior quote, 10s primary freshness, provisional open reference, retrospective exclusion of >60s internal quote gaps. 454880 usable 5m blocks, 438970 adjacent pairs, Pearson -0.028459; negative in all seven UTC years and four session groups; ages 5/10/60s -0.02669/-0.02846/-0.02960. Longer horizons mixed yearly sign. Not independent replicates, no inference, missingness may bias, no economic costs applied. Mean absolute 5m move 3.443 log bps vs aggregate reference spread 2.292 bps (not paired costs). Possible liquidity pressure or quote effects E0, not proven; HYP-001 not frozen. [BEHAV protocol](experiments/behav-001.json), [method](docs/BEHAV_001.md), [journal](RESEARCH_JOURNAL.md). Robustness limited to descriptive group/age/gap comparisons.
- **GE-MKT-003 — volatility and spread tails.** DATA-QA-001 spread_activity attempt bde1c40d-5bdb-46d3-8d89-e0fc324d909d. 299464400 quotes; observed UTC hour realized log variance quartiles, 2015–2021. Top quartile quote-weighted spread P99 USD [1.21,1.22] vs bottom [.49,.50]. Full-hour rank uses hindsight; feed specific, not causal volatility filter. 2020 mean spread higher than 2019, no causal attribution. [method](docs/QA_SPREAD_METHOD.md), [journal](RESEARCH_JOURNAL.md). No economic strategy test.
- **GE-MKT-004 — reopening proxy.** Same attempt, NY18 hour P99 USD [1.71,1.72] vs other hours excluding NY16/17/18 [.82,.83]. Proxy, no confirmed universal provider reopening schedule. Quote-weighted, not fill cost or trade recommendation. [method](docs/QA_SPREAD_METHOD.md).
- **GE-MKT-005 — quote freshness.** DATA-QA-001 decision_clock d274b401-ae17-46b0-a1d1-c3fb1eb69563, 2015–2021, strict prior quote, 10s age; overlap 98.35% vs all provisional open marks 94.86% (2511090 open marks). Calendar not fully verified; freshness not executability. [method](docs/QA_CLOCK_METHOD.md), [qualification](docs/QA_QUALIFICATION_REVIEW.md).

## Literature
Canonical metadata, source URLs, authors, publication dates, sample details where accessible, access limitations and negative evidence in [LIT-001](docs/LIT_001.md). E2 means published empirical evidence as reported by screened source, not independently reproduced or fully reviewed. All last reviewed 2026-11-29; no transfer of ETF/futures effects to XAUUSD assumed. Cost assumptions and details not available from abstracts remain unknown. No local validation or deployment.
| ID | Canonical row in LIT-001 | Relevance / counterweight |
|---|---|---|
| GE-LIT-001 | Batten et al. 2017 | Precious-metal intraday seasonality; different feed and period; BEHAV/QA |
| GE-LIT-002 | Xu et al. 2020 | Commodity ETF intraday predictability; venue and timing differences; possible HYP-001 |
| GE-LIT-003 | Gao et al. 2018 | Equity ETF early/late momentum incl overnight; no next-bar gold proof |
| GE-LIT-004 | Andersen & Bollerslev 1997 | Clock-time volatility adjustment; no directional edge |
| GE-LIT-005 | What moves the gold market? 2001 | Macro releases and COMEX volatility; direction unproven |
| GE-LIT-006 | China's gold technical trading study | Negative OOS/cost evidence, different venue; source full-text blocked; publication year/metadata recheck before reuse given pre-2022 screening constraint |
| GE-LIT-007 | Sullivan et al. 1999 | Data snooping and bootstrap; GE-STAT-001 |

## Methodology and engineering
- **GE-STAT-001** E1/E2: [research protocol](docs/RESEARCH.md) and GE-LIT-007. Predeclare family, matched exposure baseline, chronological purging, block resampling and Holm adjustment. No guarantee of validity absent assumptions; implementation/inference pending.
- **GE-EXEC-001** engineering evidence, not financial E4/E5: [BT-001](docs/BT_001.md), quote-side replay, latency, observed equity and gaps. No broker calibration. Stage D and E2 flat-only passes; 1,801,550 ticks across 28 days, zero orders; operator output, not trading evidence.
- Risk and FTMO assumptions: [data and execution](docs/DATA_AND_EXECUTION.md), [roadmap](docs/STRATEGIC_ROADMAP.md), [protocol](docs/RESEARCH.md). Verify current rules before deployment.
- Negative/inconclusive: initial common-market screen and MARKET-003 inconclusive; see [Phase 0](docs/PHASE_0_RESULTS.md). HYP-002 rejected, see GE-MKT-008. Preserve future failures in registry and journal.
- Canonical registry: experiments/registry.sqlite3; plans experiments/*.json; [journal](RESEARCH_JOURNAL.md); [checkpoint](docs/NEXT_SESSION.md). Local database not independently inspected remotely.

## Supplemental mechanism literature | 2026-11-29
- GE-LIT-008 E2: Nagel (2012), Evaporating Liquidity, RFS 25(7), 2005–2039, https://academic.oup.com/rfs/article-abstract/25/7/2005/1602153; working paper https://doi.org/10.3386/w17653. Equity reversal/liquidity provision, abstract-level. No five-minute gold applicability established; cost/sample specifics not reviewed. Relevance: HYP-001 proposal.
- GE-LIT-009 E2: Hendershott & Menkveld (2014), Price Pressures, JFE 114(3), 405–423, https://www.sciencedirect.com/science/article/pii/S0304405X14001639. Daily NYSE intermediary inventory and temporary price pressure, abstract/metadata only; not a transferable CFD edge. See docs/HYP_001_DESIGN.md for mechanism, counterevidence and limits. No reserved-period outcomes.

## GE-MKT-006 — intended-use timing feasibility
E3 descriptive, operator-reported HYP-COV-001 attempt 76974c53-1741-4e0b-a82b-6e412aab430e; [frozen plan](experiments/hyp-cov-001.json), [outcome and hashes](docs/HYP_001_DESIGN.md). XAUUSD 2015–2021, 12 NY weekday slots/day, 5m observation/hold, 10s freshness, 250ms delay and 5s quote-arrival windows. 21282/21924 joint-ready, 21032/21282 exit proxy available; annual gates fail 2015/2018/2019. Provisional schedule; no actual fills, P&L, stop risk, or causal reason for missing quotes established. Profitability untested, robustness limited, FTMO inconclusive, deployment not approved. Original design blocked. Reviewed 2026-11-29.

### GE-MKT-006 supplemental timing review
Parent review 7790ad96-9050-4dca-98cf-dbb23e171c20; 189/250 late exits within >5–10s, 58 >10–30s, 3 >30–60s; max 39.61s; no same-day censoring. Operator-reported, parent artifacts verified locally by review. Does not change gate, prove fillability or establish causal mechanism. [Review details](docs/HYP_001_DESIGN.md); [new intended-use proposal](docs/HYP_002_DESIGN.md).

## GE-MKT-007 — half-hour timing feasibility
E3 descriptive, operator-reported HYP-COV-002 c24a1976-774d-4930-ad6f-fb750ee0e024, [plan](experiments/hyp-cov-002.json), [results/hashes](docs/HYP_002_DESIGN.md). 2015–2021 XAUUSD, three NY morning slots, 30m observation/hold, 10s freshness, 250ms latency, 30s service windows. 5377/5481 joint-ready (98.10%), 5377/5377 timely exit proxies, 21 observed >60s gaps. All seven annual gates passed. 5s sensitivity fails 2015 entry readiness; primary unchanged. No guaranteed fills, profits, independent validation, or FTMO suitability; original failed HYP-COV-001 retained. HYP-002 is a new E0 directional research probe, [plan](experiments/hyp-002.json); subsequently completed and rejected, see GE-MKT-008. Last review 2026-11-29.

## GE-MKT-008 — negative directional discovery
E3 negative evidence; [HYP-002 results and hashes](docs/HYP_002_RESULTS.md), [frozen plan](experiments/hyp-002.json). Operator-reported 3388 matched trades per arm, 1827 weekdays, 2015–2021 XAUUSD. Reversal and continuation rejected: base net -$15968.80/-$16850.40, stress -$31976.90/-$32765.60, Holm adjusted p=1 both, drawdown fails. Reversal midpoint gross +$439.095 versus modeled friction $16407.895. No independent validation, actual cost calibration, FTMO suitability or deployment approval. Narrow result only; no retuning or holdout access. Reviewed 2026-11-29.
