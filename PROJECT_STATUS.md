# GoldEdge status — 2026-11-28

## Current state
- Phase 1 core infrastructure is operational on the user's Windows PC (CPython 3.13.17 x64; C:\GoldEdge).
- User-reported local test run: 21/21 passed in 0.258 s; synthetic smoke attempt 0ebb3691-bc74-4085-b944-77f728297a03 completed (1,000 paths). These are engineering checks, not trading evidence.
- Original history restored from source-history.bundle; private GitHub repository synchronized by user; ChatGPT read access verified. This status change is proposed on a separate branch.
- Phase 0 remains inconclusive: 62/80 scheduled hours retrieved; 6/20 common eligible dates versus 12 required. All four markets remain eligible. See docs/PHASE_0_RESULTS.md.
- No strategy validated, no capital committed. Preserve 2015–2021 discovery, 2022–2023 walk-forward, and 2024–2026 sealed final test.

## Next actions
1. Verify CI on the proposed infrastructure change, review and merge, then pull main locally.
2. Establish FTMO Free Trial/demo access and read-only quote/specification capture. No orders.
3. Before inspecting new samples, preregister a larger session-stratified development calendar, coverage thresholds and separate spread calibration sample; verify provider cadence and licensing. See docs/PHASE_0_RESULTS.md and docs/DATA_AND_EXECUTION.md.
4. Evaluate all-in costs, freshness and risk-sized lot granularity across XAUUSD, EURUSD, US500 and US100. No selection without adequate evidence.

## Operating rules
- PROJECT_MASTER.md defines the mandate; RESEARCH_JOURNAL.md and experiments/registry.sqlite3 preserve experiments.
- Keep credentials and raw data local. Do not publish broker credentials or account identifiers. Existing SQLite registry remains tracked; avoid parallel writes and review metadata before pushing.
- CI should run synthetic/unit tests only, not download market data, run smoke experiments against the committed registry, or access holdout data.
- Medium for installation and routine coding; High for preregistration, statistical design and final validation. Remind user before switching. Work quota may be exhausted; local execution remains available.
- Update this status after milestones, distinguish verified results from pending work, and retain negative findings.
