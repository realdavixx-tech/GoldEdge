# GoldEdge strategic roadmap | 2026-11-29

Mandate: independently discover statistically robust, sustainable automated edges suitable for FTMO. Capital preservation and sustainability before challenge speed or historical returns. Evidence, reproducibility, auditability, negative findings, simplicity and independent criticism before complexity. No profitable strategy established. XAUUSD is V1 primary for data suitability only; preserve instrument-independent architecture.

## Stages
V1: qualify discovery data (DATA-QA-001), characterize spreads/costs, sessions, volatility, liquidity proxies, returns/tails, momentum, mean reversion, breakouts and regimes; build realistic independent backtesting, preregister simple hypotheses, validate robustness and simulate complete FTMO lifecycles. Dependencies determine order. No uncontrolled parameter sweeps.
V2: only after credible V1 evidence, validated strategies, independent mandatory risk controls, portfolio coordination where justified, calendar, MT5 adapter and extended demo.
V3: cross-market research, regime/edge decay monitoring, standalone Terminal (equity, positions, analytics, explainable decisions, calendar, notifications, controls, health), reliable deployment.
V4: ML, economic surprise, news/NLP, portfolios, additional markets and adapters only if incremental evidence justifies complexity. No premature dashboard, downloads, ML or orders.

## Research controls
Frozen docs/RESEARCH.md governs. 2015–2021 discovery; four 2022–2023 walk-forward folds; 2024–2026 one sealed final evaluation after year ends; 2027+ prospective (truly prospective only after freeze). Reserved acquisitions require leakage-safe protocol. Freeze rules, parameters, costs, thresholds before evaluation. Failed holdouts are consumed, not recycled. Record every variant and negative result; use dependence-aware inference, multiple-testing correction, sensitivity, block bootstrap, tail and path risk. Investigate DSR, PBO, purged/embargoed validation, Reality Check/SPA when assumptions justify. Report net expectancy, PF, Sharpe, Sortino, drawdown, Calmar, frequency, tails, stability, costs and uncertainty, challenge and survival probabilities.
Candidate families (not proven): intraday time-series/session momentum, opening range breakout, London/New York effects, volatility-conditioned mean reversion, compression/expansion, failed breakouts, objective liquidity sweeps, cross-market predictors, post-announcement continuation/reversal. Simple mathematical rules, matched benchmarks/nulls and alternative explanations first; diversification must be measured.

## Architecture
Data: immutable provenance, historical/live quotes, calendars, macro, cross-market and eventual news. Quoted volume is feed-specific, not exchange volume.
Research: offline reproducible experiments, backtesting, validation, inference and registry.
Engine: feature availability, signals, strategies, regimes and optional ML.
Risk: independent non-overridable FTMO limits, floating P&L, sizing/exposure/correlation, news, kill switch, connectivity and duplicate-order protection.
Execution: independent adapters, official MT5 Python initially; no orders now. Verify provider and FTMO permissions, platform capabilities and actual execution. Future cTrader optional.
Terminal: deferred monitoring/control interface.
Realism: bid/ask, fees, latency, slippage, contract/lot/margin, stops, gaps, swaps, rejection and sessions; no favorable assumed OHLC path or guaranteed fills. Dukascopy != FTMO. Broker calibration and stresses mandatory. Verify official current account/stage limits, reset timezone, floating losses, fees, restrictions and prohibited practices before deployment. Simulate pass/breach/unresolved/time and survival; no paid challenge or capital before evidence.

## External data and ML
Calendar first for compliance/risk/segmentation, then DXY, yields, real rates, silver, VIX, Fed, inflation, employment and expectations as hypotheses. Evaluate Dukascopy, MT5, FRED/ALFRED, Fed, ECB, CFTC, GDELT and calendar sources for free access, permissions, provenance and historical accuracy. Distinguish event/publication/availability times, original/revised values and contemporaneous consensus; point-in-time joins only. No HFT news ambitions.
ML after simple baselines: logistic regression, RF, XGBoost, LightGBM, HMM for filtering, expected returns, probabilities, regimes, volatility, risk, decay or classification. Neural/RL optional. Require incremental net OOS value, calibration, leakage/selection/hyperparameter/drift controls. No LLM-only trade execution.

## Operations
Windows i9-13900KF/32GB/RTX3080; Polars, Parquet, bounded CPU parallelism, GPU only if justified. Pi4 optional later monitoring; VPS only if deployment merits. Plus: Medium/Instant routine, High critical research/statistics/risk, stronger only as needed; no subscription upgrade absent bottleneck. Prefer free/open-source. Preserve Git/registry/raw/failed attempts. Review academic/current official sources where material. Distinguish reported vs independently verified facts, proposals, blockers and user actions. Update docs after milestones.

## GoldEdge Knowledge
Permanent external research memory: MASTER_KNOWLEDGE.md, RESEARCH_INDEX.md and docs/KNOWLEDGE_POLICY.md. Evidence classifications E0–E5 with separate statistical/economic/robustness/FTMO/deployment axes. Preserve contrary evidence and leakage disclosures. Reuse canonical literature and experiment records; no RAG/vector infrastructure until justified, no AI execution authority. Integrate incremental knowledge updates without delaying backtesting gates.
