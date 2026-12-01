# Study 001 · Larry Harris on trading and exchanges

Reviewed 1 December 2026. Start with the [encyclopedia](README.md) for concepts and the [research index](../../RESEARCH_INDEX.md) for empirical evidence. This study records what the source adds, where its explanations compete, and what GoldEdge could observe.

## Source and verification

Larry Harris, *Trading and Exchanges: Market Microstructure for Practitioners*, original Oxford University Press edition in the Financial Management Association Survey and Synthesis Series. The print title and copyright pages give **2003** and the number line includes 1. Oxford Academic records **24 October 2002** as the publication date for the same print ISBN. Print ISBN 9780195144703 (0-19-514470-8), Oxford Academic online ISBN 9780197703854, book DOI 10.1093/oso/9780195144703.001.0001. Citations below use printed pages and the original print edition. [Oxford Academic](https://academic.oup.com/book/52292) · [Print-edition preview](https://api.pageplace.de/preview/DT0400.9780199726547_A24395270/preview-9780199726547_A24395270.pdf#page=4) · [ENC:D32](sources.md#d32)

| Copy | Verified access and quality |
|---|---|
| Publisher-edition distributor preview | 66 PDF pages, SHA-256 `f9ee56ed1fada8c875806fc2cd4df476647792dd2c6e1c1e6d5736a85d784437`. Strict pypdf 6.21.4 parsing found nonempty text on all 50 chapter pages reviewed. Contents spans PDF pp. 12–13. Printed pp. 3–53 map to PDF pp. 16–66. The final page is printed p. 53, so the preview covers two full chapters and part of Chapter 3. |
| Local library candidate | Read-only fingerprint and Poppler metadata verified a 657-page, unencrypted PDF container. The file hash matched before and after the study. Provenance and processing rights remain unverified. Edition identification within this file, page-by-page completeness and extraction quality remain open. |

Prose was legible, with split words, unreliable fractions and column-order loss in extracted tables. Poppler renders anchored spot checks of the figures, the end of the preview and the worked examples. Page images confirmed internal source inconsistencies on p. 25 (contract count in the margin calculation) and pp. 29–30 (FX quote orientation and markup decimal). Neither example supplies a calibration input. The public preview was used for private reading and independent synthesis. The repository contains references and original notes.

## Chapter selection and progress

All 29 chapters were mapped from the complete contents. Priorities reflect expected additions to the encyclopedia, observability and likely relevance to generating or rejecting a mechanism. **High** means deep reading, **medium** means targeted sections, and **low** means defer until an explicit gap arises. The first batch covered the introductory chapters and the available industry excerpt. An unread chapter can still have high priority.

| Ch. | Topic and start page | Priority and reason | Reading status |
|---:|---|---|---|
| 1 | Introduction · 3 | Medium · Shared foundations for liquidity, informed flow and competitive entry | Studied pp. 3–10 |
| 2 | Trading Stories · 11 | High · Order intent, urgency, routing, partial completion and quote-to-fill gaps across venues | Studied pp. 11–30 |
| 3 | The Trading Industry · 32 | Medium · Intermediation, contract identity, clearing and volume definitions | Partial pp. 32–53, pp. 54–67 deferred |
| 4 | Orders and Order Properties · 68 | High · Fill probability, immediacy, exposure to informed takers and order conditions | Unread, next |
| 5 | Market Structures · 89 | High · What quotes, orders and trades mean across dealer, auction and other systems | Unread |
| 6 | Order-driven Markets · 112 | High · Queue priority, matching and selection into fills | Unread |
| 7 | Brokers · 139 | Medium · Agency incentives and the routing/measurement boundary | Unread |
| 8 | Why People Trade · 176 | High · Non-informational motives and the sources of repeatable liquidity demand | Unread |
| 9 | Good Markets · 202 | Medium · Which dimensions of market quality matter for an intended use | Unread |
| 10 | Informed Traders and Market Efficiency · 222 | High · Information acquisition, price discovery and limits to forecasting | Unread |
| 11 | Order Anticipators · 245 | Medium · Distinguish predictable lawful public flow from private intent and prohibited conduct | Unread |
| 12 | Bluffers and Market Manipulation · 259 | Low · Defer pending a specific data-integrity or compliance question | Deferred |
| 13 | Dealers · 278 | High · Inventory, asymmetric information and competition for flow | Unread |
| 14 | Bid/Ask Spreads · 297 | High · Economic drivers of spread and implications for executable hurdles | Unread |
| 15 | Block Traders · 322 | Medium · Select leakage and concessions where they clarify temporary pressure | Unread |
| 16 | Value Traders · 338 | High · Liquidity provision on longer horizons, valuation uncertainty and convergence risk | Unread |
| 17 | Arbitrageurs · 347 | High · Convergence, replication and costs that can sustain basis differences | Unread |
| 18 | Buy-Side Traders · 380 | High · Order placement under urgency, disclosure and completion constraints | Unread |
| 19 | Liquidity · 394 | High · Immediacy, depth, resiliency and mechanisms behind variation | Unread |
| 20 | Volatility · 410 | High · Information versus transitory variation and implications for measured risk | Unread |
| 21 | Liquidity and Transaction Cost Measurement · 420 | High · Benchmarks, bias and cost attribution | Unread |
| 22 | Performance Evaluation and Prediction · 442 | High · Attribution, skill versus exposure and the durability of inferred performance | Unread |
| 23 | Index and Portfolio Markets · 484 | High · Cross-instrument linkage relevant to US100 and US500 | Unread |
| 24 | Specialists · 494 | Low · Historical venue design with limited direct transfer to present CFD execution | Deferred |
| 25 | Internalization, Preferencing, and Crossing · 514 | Medium · Routing incentives, internal matching and selection of flow | Unread |
| 26 | Competition Within and Among Markets · 524 | Medium · Test limits to concentration and competition in closely related venues | Unread |
| 27 | Floor Versus Automated Trading Systems · 543 | Low · Historical comparison, revisit for a specific matching or access question | Deferred |
| 28 | Bubbles, Crashes, and Circuit Breakers · 555 | Medium · Tail liquidity and discontinuous execution under rule changes | Unread |
| 29 | Insider Trading · 584 | Low · Legal and governance context, revisit with current primary authority if needed | Deferred |

## What the chapters add

### Immediacy, informed flow and who pays

**Harris, E1 economic mechanism, §§1.4–1.5, pp. 5–8.** An urgent participant pays to locate available size and transfer risk now. A patient dealer or resting order can supply it. The supplier accepts exposure to other traders' choice of when and whether to trade, and can earn a concession only if that compensation covers adverse markouts, inventory risk and fees. A liquidity-motivated hedger can willingly bear a concession in one leg because the combined business exposure improves. The book's relative-transfer argument is about a specified benchmark or matched contract legs. Absolute ownership returns can include cash flows and risk premia, and hedging utility can accrue on both sides.

**GoldEdge interpretation.** Start by asking what the counterparty gains from trading now, what makes our willingness to wait scarce and who competes to capture the same concession. A fast informational move favors the informed taker. A finite, externally motivated imbalance can favor a supplier if pressure eases and capital can tolerate the interim move. Both can coexist. Competing suppliers can bid away the compensation and worsening volatility can make a wider spread insufficient. A persistent change in the common price, a short-lived inventory imbalance, bid–ask bounce and a stale price can all produce different versions of the same apparent chart pattern. Label assumptions about participant motive as E0 unless the data identify them. [ENC:MC-013](mechanics.md#mc-013) · [ENC:EX-009](execution.md#ex-009)

**Independent evidence and limits.** Glosten and Milgrom derive a positive spread from informational asymmetry under their dealer model, including with competitive expected profits of zero (E1). Inventory, quote granularity and weak competition are other explanations for wide spreads. Evans and Lyons on older interdealer FX and Cont, Kukanov and Stoikov on 2010 U.S. equities supply E2 contemporaneous flow/price relationships. Their signed inputs and timing differ from provider quote revisions. The 2021 FX fixing study provides E2 evidence consistent with clock-linked inventory pressure and reports material sensitivity to the assumed spread. GoldEdge HYP-002 rejected its specific discovery candidates after modeled costs, which bounds what can be inferred from local midpoint reversal. [L2 T01](../research/lit-002/methods.md) · [L2 S05–S07](../research/lit-002/empirical.md#s05) · [GE-MKT-008](../../RESEARCH_INDEX.md#ge-mkt-008--negative-directional-discovery)

### Execution outcomes depend on the order population

**Harris, practitioner illustrations, §§2.1–2.5, pp. 11–22, and §2.7, pp. 26–27.** The cases show that patience, disclosure and available size change the terms of a trade. A price-constrained order trades only under some paths. An institutional order may combine uncertain crossing allocation, a negotiated block and later fills. A dealer may quote different terms for different sizes, and the market can reprice while an order is in flight. Comparing that fill with a quote remembered from the decision time can mistake repricing for execution quality.

**GoldEdge interpretation.** The comparison unit is the initial order intention with its side, quantity and deadline. Evaluate filled and unfilled quantity on a common clock, distinguish decision-to-arrival movement from the execution-side concession, then track the post-fill markout separately. Waiting may improve entry on completed orders while losing the desirable trades that run away. For a buy limit, an ask touch by itself establishes only a quote event. Even a trade print at the limit gives incomplete evidence about our allocation. An OTC contract requires its provider's order acceptance and price rules. A one-feed midpoint series provides neither an exchange queue nor a provider fill record. [ENC:EX-006](execution.md#ex-006) · [ENC:EX-008](execution.md#ex-008)

### Contract identity, intermediation and measured activity

**Harris, practitioner illustrations and institutional description, §§2.6, 2.8–2.9, pp. 22–26 and 28–30, and §§3.1–3.4.3 excerpt, pp. 32–53.** A commodity hedge can separate the benchmark from the local basis and still require cash for variation margin. An FX customer can receive a different size-dependent quote from the dealer-facing quote used to cover the transaction. An agency broker, a principal dealer, a matching venue and a clearing intermediary solve different problems. A single end-user transfer can generate several reported intermediary trades. Those prints measure activity under a specified reporting perimeter.

**GoldEdge interpretation.** Before comparing quotes, identify who offers the trade, instrument and tenor, clock, executable sizes, contract cash flows and settlement. Common economic exposure can explain comovement while basis, dividends, funding, roll or availability prevent replication. Price discovery can happen in futures and transfer to an OTC quote faster than a client can act. The contrast within Hasbrouck's index sample and variation in the London/COMEX gold study argue against assuming a permanent leader. Both are E2 for named historical markets and methods. Neither establishes a delayed gain in a CFD or a source of actionable private flow. [ENC:MC-001 and MC-011](mechanics.md) · [L2 S04](../research/lit-002/empirical.md#s04) · [L2 S18](../research/lit-002/empirical.md#s18) · [COST-001 feed transfer](../research/COST_001_MARKET_ECONOMICS.md#source-transfer-limitations)

## GoldEdge research implications

The existing records describe provider bid/ask quotes, update timestamps and coverage. They support quoted spreads, strictly prior midpoints and quote freshness within admitted samples. Signed completed trades, consolidated flow, customer inventory, queue priority, live fills, rejection rates and an executable external comparison remain unverified for the intended use. The prior four-market screen has sparse matched coverage and modeled costs. Its relative rankings are provisional. [COST-001 comparative economics](../research/COST_001_MARKET_ECONOMICS.md)

| Instrument and candidate horizon | Participant mechanism and competing explanation | Observable boundary and economic gate |
|---|---|---|
| XAUUSD · seconds to minutes | Gold futures or bullion participants can reprice on macro information. Commercial inventory and thin sessions can create pressure, while simultaneous USD news and asynchronous marks can create apparent lag. | Provider spread and quote age can characterize local trading conditions. Identifying venue leadership needs synchronized, permissioned futures and spot observations. Crossing, latency, news gaps and wider spreads can consume residual movement. |
| EURUSD · minutes around a documented institutional clock | Benchmark users, corporates and dealers can create concentrated demand and subsequent inventory adjustment. USD news, changing fix rules and ordinary time-of-day seasonality can produce similar patterns. | Local bid/ask updates cannot identify customer flow. A clock can be specified from dated primary documentation. Full executable spread, both entry and exit, and unfilled or rejected exposure determine relevance. |
| US100 · seconds to minutes around the cash open/close | Index-futures hedgers and cash basket traders can differ in urgency. Constituent repricing, auction clearing or a stale CFD can produce apparent futures leadership. | Need product-specific NQ or corresponding benchmark data, exchange timing, CFD basis and provider quote freshness. Open/close price jumps, size bands and execution delay can erase a short-horizon opportunity. |
| US500 · seconds to minutes around the cash open/close | Broad index baskets, futures, ETF and auction participants can transmit information or absorb concentrated flows. Market beta, dividends and rolls can mimic a forecastable spread. | Require contemporaneous ES or a specified cash/ETF comparator, contract and calendar matching, and executable CFD terms. Related US100 and US500 moves share equity exposure and require joint dependence treatment. |

**E0 questions for future feasibility review**

1. **Cost conditioning.** Does a spread/freshness state available at the decision clock predict worse delayed quote-side cost or execution availability at matched same-symbol, session and past-volatility observation times? Start with a prespecified cost/coverage endpoint and retain unavailable observations. Quote-only results would support a provider-specific description. Actual acceptance and realized shortfall require a separate eligible execution ledger.
2. **Information transfer.** With synchronized received-time data, is there any same-direction midpoint response left after the chosen delay, and how much remains after quote-side costs? Specify one lead source, causal basis adjustment, delay and matched information-free clock before examining outcomes. Use comparable exposure and a no-trade net reference for any eventual economic test. Unstable clocks, stale quotes or synchronized common news can invalidate a directional interpretation.
3. **Temporary demand and execution policy.** At an independently documented participation event, does the post-event move decay versus matched non-event clocks after separating the concurrent common-price move? Participant attribution needs direct admissible evidence. A subsequent passive/aggressive comparison would hold order intention and deadline fixed and include unfilled opportunity cost, acceptance and order-level eligibility. Costing only favorable fills could reverse the ranking.

**Admission and decision status.** The interpretations are educational E1 and the GoldEdge questions are E0. The studies already in the index retain their E2 or E3 scope. This batch has no new market sample, statistical result, net performance or robustness assessment. FTMO suitability is unqualified and deployment is unapproved. Any eventual assessment must evaluate product/stage-specific equity and reset rules, fill and gap stress, financing and outstanding inventory. No position held through a reset can be evaluated from closing P&L alone. [ENC:RK-009](risk.md) · [FTMO Trading Objectives](https://ftmo.com/en/trading-objectives/)

Only a separately approved and frozen design can use 2015–2021 discovery. Keep 2022–2023 chronological walk-forward, 2024–2026 sealed final evaluation and 2027+ reserve/prospective under their existing gates. Screen supporting literature for timing and outcomes before admitting it to design. Reuse the published scope of HYP-002 and HYP-004 as negative evidence. Their plans and outcomes remain closed. [Frozen research protocol](../RESEARCH.md) · [HYP-004 research record](../research/HYP_004_RESEARCH_RECORD.md)

## Continuation checkpoint

**Next high-priority batch starts at Chapter 4, printed p. 68.** Establish access to a complete, rights-verified copy or licensed chapter before continuing. For a newly admitted local PDF, record edition/fingerprint, check first and last pages, map the contents to printed pagination, and test extraction against a rendered multi-column and numerical page. Compare order condition, expiration, priority, fill observability and adverse selection against ENC:MC-010 and ENC:EX-006. Then take Chapters 5–6 as the venue and matching batch and save a checkpoint after each batch.

**Chapter 3 resumes at printed p. 54** if a specific institution or market taxonomy gap warrants its remaining pp. 54–67. Its pp. 32–53 are already reviewed. Later high-priority batches cover participants and information (8, 10, 13–14), trade and price mechanisms (16–20, 23), and measurement (21–22). Fold a medium chapter into a batch only when it answers a named question. Remaining gaps include order-state rules by venue, separating inventory risk from informational spread, causal quote-to-fill attribution, and validated cost, path risk and capacity across the four intended products.
