# GoldEdge — five M5 XAUUSD / US100 original baselines

Operator research handoff, 2026-12-03. Status: design only, all five exact baselines and both book-inspired variants untested according to handoff; equivalence audit pending against private registry. Stable design IDs GE-M5-01 through GE-M5-05; suffix B0 denotes original baseline, C1 denotes matched comparator, V1 denotes the added book-inspired variant (03 and 04 only). IDs are documentation identifiers, not registered experiments. Preserve the original rules below; any clarification, implementation choice or amendment must be separately recorded before outcomes. No historical run, new acquisition, reserved-data access, trading or paid challenge authorized by this handoff. No Codex.

## Objective and evidence

Identify a strategy or portfolio capable of passing both evaluation phases of a $100,000 FTMO 2-Step Standard account and retaining it over time. Existing user frequency objective: at least one valid executed portfolio trade per trading day on average, ideally 1–3, without forcing a trade. Account success is not established by average trade frequency or a historical profit alone.

Operator reports BOOK-010 review covered all four Volman extraction parts, implementation master, engineering baseline and checksum list. The source package describes seven EURUSD 70-tick entry families; our five designs use M5 gold and US100. Transferable concepts: directional pressure at a boundary, sequence of breakout attempts, retest quality, room before an opposing level. The book's numerical pip thresholds, targets and stops have no established equivalent here. Treat every ATR threshold and clock in the following designs as a GoldEdge adaptation, not author-specified or tested rules. The two V1 variants are inspired by the book, not literal reproductions. Preserve separate source and adaptation provenance; do not claim new source reinspection for this handoff.

## Original common rules (B0)

Use completed five-minute midpoint bars. A is the 14-bar Wilder ATR, frozen before the trigger bar unless specified otherwise. Enter at the first executable quote after confirmation. Buy at the ask and sell at the bid. R is the distance from the actual entry fill to the initial stop. Mirror the rules for shorts. Take the first qualifying signal per strategy per day. Skip entries if the stop or target has already been crossed. Use local London and New York times with daylight-saving adjustments.

## GE-M5-01-B0 — US100 opening-range breakout and retest

Mark the 09:30–09:45 New York range. For a long, require a close at least 0.10A above the opening high by 10:30. Within three bars, price must touch the high or come within 0.10A above it, then close above both the level and the retest bar's open. Cancel on an intervening close inside the range or a retest more than 0.25A below the high. Stop 0.10A below the retest low, target 2R, and flatten at 11:30.

C1: compare with entering the initial breakout. Keep the retest rules intact in B0. Record maximum outward excursion in A between breakout and retest, using only prices known by entry. Test whether establishing distance outside the range matters. Closest book analogy: Advanced Range Break.

## GE-M5-02-B0 — XAUUSD failed London breakout

Mark the high, low and midpoint from 00:00 up to 07:00 London. Between 07:00 and 10:00, watch the first breach of either extreme. For a short, require an excursion of 0.15A–0.75A above the high and a close back below it on the breach bar or the next bar. Cancel if the excursion exceeds 0.75A, both extremes are breached, or the midpoint trades before entry. Stop 0.10A above the excursion high and target the overnight midpoint. Require at least 1.5R of room. Flatten at 11:00.

C1: compare with fading the first 0.15A excursion immediately. Before the breach, label whether price approached directly across the range or compressed against the boundary. Define labels before testing and allow unclassified. Hypothesis: direct approach may produce a better fade; pressured boundary may break again after reclaim. Diagnostic only initially.

## GE-M5-03-B0 — XAUUSD compression breakout

Evaluate from 08:00 to 11:00 New York while London is open. Define resistance as the highest high of the 12 bars immediately preceding a four-bar buildup. All four buildup bars must close below resistance. At least three highs must fall within 0.15A of it, and total four-bar range must be no greater than 0.80A. Buy after the next bar closes 0.05A–0.40A above resistance. Stop 0.10A below the buildup low, target 2R, and exit after 12 bars or at noon New York, whichever comes first.

C1: compare B0 with equivalent level breaks lacking the buildup requirement.

V1 (highest-priority book comparison): keep every B0 rule and require at least two of the three successive buildup-low comparisons to be nondecreasing, with fourth low strictly above first. Mirror with highs for shorts. Isolate whether directional pressure adds value beyond four bars merely sitting near resistance. Numerical rule is a GoldEdge adaptation.

## GE-M5-04-B0 — US100 first pullback after an opening drive

Freeze A before 09:30 New York. For a long, require the 10:00 close to be at least 2A above the open and in the top quarter of the opening half-hour range. Fix the opening-drive high. First pullback starts with a lower low and must retrace 25%–50% of distance from open to fixed high. Buy after first qualifying close above previous bar's high. Cancel if retracement exceeds 50%, a new drive high forms before 25% retracement, or entry has not occurred by 11:00. Stop 0.10A below pullback low, target fixed drive high, require at least 1.5R of room, flatten at noon.

C1: compare with buying the drive at 10:00. Record the first intrabar crossing of preceding bar's high separately from the first qualifying close. An earlier failed crossing matters when counting attempts; B0 entry remains close-confirmed.

V1 (second book comparison): observe the first qualifying break without entering. Require at least one adverse close, renewed test of pullback area, and fresh close above previous bar's high. Define retest tolerance and attempt-counting rules before testing. Retain depth limit, stop rule, target, minimum reward and deadlines. Score per original opening-drive opportunity, including zero on mornings when waiting misses the move. Measure overlap with strategy 1 before combining them.

## GE-M5-05-B0 — US100 partial gap fill after a failed extension

Use same CFD feed for last midpoint before prior full session's 16:00 New York close and first midpoint at or after today's 09:30 open. Require both quotes within five seconds of their boundaries. Skip shortened sessions. Require absolute gap at least half the median US cash-session range over previous 20 full sessions. For gap up, mark 09:30–09:45 high. Between 09:45 and 10:30, sell after a bar trades above that high and closes back below it. Skip if gap midpoint has already traded. Stop 0.10A above failed extension, target gap midpoint, require at least 1.5R, flatten at 12:30.

C1: compare with fading every qualifying gap at 09:45. Keep independent of Volman: package offers little direct support for gap-fill mechanism. Boundary-quote quality and concentration in unusually large gaps are main issues.

## Shared path diagnostic (not a filter)

At signal time record nearest already-confirmed opposing level between proposed entry and target, its distance in R and independent prior visits. Consecutive bars resting against one price count as one visit. Define level confirmation and movement separating visits before inspecting outcomes. Distinguish clear path from insufficient data to identify level. Initially log without rejecting trades. Meaningful obstacle strength is partly discretionary in source.

## Research order, execution and account design

Start 01 and 02 as standalone baselines. When testing what the book adds, prioritize 03 B0 vs V1, then 04 B0 vs V1. Preserve remaining observations as diagnostics; no extra signal variants beyond declared comparisons. Check existing experiments for equivalent rules before scheduling a run. Freeze rules, baselines, diagnostics and comparisons before inspecting returns. Discovery 2015–2021; chronological walk-forward 2022–2023 only with separate authorization; 2024–2026 sealed; 2027 onward reserved. Record all candidates, missing coverage and failed results. Account for multiple comparisons, including both V1 variants.

Replay executable bid/ask quotes with commissions, latency, adverse slippage and lot-size constraints. Stress spread and slippage costs by 50%. Risk 0.25% of initial capital per trade including costs ($250 modeled planned risk), one open position across both instruments, at most two entries per Prague trading day. Strategy order 1–5 for simultaneous signals. Apply five-minute buffer around relevant restricted releases and flatten before buffer starts. Verify current FTMO rules and symbol specs before any authorized account simulation; no assertion here about current FTMO targets, rules or fees. Actual stop losses can exceed modeled risk during gaps or execution delay. Do not equate modeled risk with guaranteed loss limit.

Report net R per trade AND per original eligible opportunity, trade frequency, improvement over matched baseline, trading-week uncertainty, drawdown and profit concentration. Combined account: estimate probability of passing both evaluation phases within 12 months, median time among passes, and probability of surviving following 12 funded months with positive cumulative net P&L under stated payout policy. Distinguish breaches from unfinished evaluations. Define the funded survival denominator and report unconditional joint pass-and-survive probability as well as conditional survival among passes. State payout policy, phase resets, trading calendars, time horizon and uncertainty before simulation; this is a design clarification, not an outcome assumption.

Advance to forward demo only if walk-forward net expectancy positive, beats matched baseline, remains positive under stressed costs, and all binding original research protocol and independent risk/validation gates satisfied. First book comparison of interest: rising lows improve gold compression breakout after costs when every other rule stays fixed. No promotion or demo authorization now.

## Required freeze items (unresolved, not changes to B0)

- Define causal bar/ATR initialization, missing-bar handling, exact half-open time boundaries, eligible-day and first-signal consumption rules, touch/cross tie ordering and pre-fill stop/target-cross semantics. Resolve stop/target construction and rounding before fill when target is based on actual R. For multi-bar setups freeze the ATR observation point(s) for breakout and subsequent retest/pullback; 04 explicitly freezes before 09:30. No silently different ATR per comparison.
- Define comparator-specific stop geometry known at comparator entry: 01 initial breakout cannot use future retest low; 02 immediate fade cannot use future excursion high; 04 drive entry cannot use future pullback low and its fixed drive high may already have traded; 05 09:45 gap fade cannot use later failed-extension high. 03 no-buildup control needs an outcome-independent stop reference, same resistance/lookback and clocks. Explicitly settle these before registering; no lookahead, no change to B0. Report matched original opportunities and zero for valid skipped entries; unknown coverage is not zero.
- Define 02 breach approach labels, 04 adverse close/retest tolerance and intrabar attempt identity, 03 London-open calendar, and all five opposing-level diagnostic definitions before outcomes. Record the source of each choice and preserve unclassified/unknown data.
- Confirm historical US100 prior-close adjustment basis, dividend/cash adjustments and 20-session warmup; current contract mapping, tick sizes, commissions, volume constraints, spread/latency and dated release calendar coverage. Qualify specific windows, not the entire feed by assumption. If missing, block that design rather than silently drop inconvenient dates.
- Freeze trial family, shared support, paired opportunity denominator, week/block uncertainty and multiplicity correction consistent with original protocol (new explicitly registered family for wider search). Verify private registry equivalence before scheduling. No tuning after walk-forward.

## Preliminary tracked-evidence overlap review (not a completed private-registry audit)

- 01: [HYP-004 plan](../../experiments/hyp-004.json) is a rejected XAUUSD 09:30–10:00 first-breach continuation to noon, not US100 15-minute close-confirmed breakout/retest with fixed brackets. Channel-break OHLC30-04–06 related but different. Neither proves 01 works or fails.
- 02: [OHLC Screen 30](OHLC_SCREEN_30.md) trials 10–12 tested rolling-extreme rejection; HYP-002 rejected gold reversal/continuation. Different overnight anchor, breach and reclaim sequence; preserve counterevidence.
- 03: OHLC30-16–18 low short/long TR ratio plus expansion, including XAUUSD; not the fixed 12+4-bar geometry or rising-low increment. No shortlisted OHLC30 candidate.
- 04: OHLC30-07–09 trend pullback/reclaim and 21–23 ATR impulse related, not exact fixed opening drive/retracement/attempt rules. Measure 01/04 overlap.
- 05: OHLC30-24–25 cash-open gap retracement closest; both coverage-blocked by historical index cash adjustments, not losses. New failed-extension sequence differs; same price-basis blocker persists. See [archived OHLC batch](OHLC_SCREEN_30_ARCHIVED_BATCH.md).
- [Earlier five retail FTMO designs](FTMO_FIVE_STRATEGIES.md) are distinct designs (closing demand, multiweek trend, quote recovery, earnings and auction shocks). Their negative/discontinued results in [retail outcomes](RETAIL_EXPLORATORY_RESULTS.md) remain. Do not overwrite that file or confuse design identities.
- [Discovery data qualification](DISCOVERY_DATA_QUALIFICATION.md): US100 full-session coverage inconclusive (989/1826 under prior Chicago full-session gate; 34,970/41,998 source hours verified). This does not settle narrower NY window feasibility for 01 or 04. Gold 299,464,400 ticks and prior NY time gates passed for specific clocks, not full London overnight readiness for 02 or exact 03 history. Targeted coverage review only after scope authorization. No new acquisition assumed.
- No exact rule match identified in this preliminary tracked review. Private central registry not accessible remotely; must inspect it read-only locally before any registration or run. Do not treat this preliminary review as proof of novelty.

See [BOOK-010 negative fixed-bracket outcome](BOOK-010_BRACKET_OUTCOME.md) for completed EURUSD evidence, and [research protocol](../RESEARCH.md) for binding methodological constraints.
