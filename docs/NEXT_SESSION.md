# GoldEdge — next actions

Current phase: **Stage 1 — BOOK-010 EURUSD data/cost qualification and synthetic replay preparation**. Upon approved integration of this checkpoint, Stage 0 reset and reconciliation is closed. Preserve its archived evidence and all negative results; do not rerun past experiments.

1. Review the [Gate 1 qualification evidence](research/BOOK-010_GATE1.md). Verify synthetic session replay tests and CI before integrating; retain the immutable Gate 0 baseline.
2. Build the restricted discovery loader against the exact verified EURUSD file manifest. Test synthetic inputs only until release. Implement durable per-day/transaction records, including raw/chart clock parity, gap/terminal exposure, all weekdays and intraday marked equity. No invented terminal fills.
3. Confirm account-specific commission, document cost uncertainty, and freeze the session/cost/risk assumptions and exploratory comparison budget. Define exposure-matched and flat benchmarks and explicit decision rules under [RESEARCH.md](RESEARCH.md). Do not adjust thresholds after outcomes.
4. Obtain explicit historical execution release with exact code/input/plan hashes and registry routing; run only 2015–2021 discovery. Keep 2021 coverage weakness visible. No sealed/walk-forward/reserve access.
5. Review the first DD and FB evidence before expanding the other five families or acquiring additional data.

No Codex, autonomous controller, market outcome calculation, order or further acquisition is authorized by this checkpoint. Do not treat a synthetic regression as empirical evidence.

Use [PROJECT_STATUS.md](../PROJECT_STATUS.md) and [PROJECT_MASTER.md](../PROJECT_MASTER.md) for current scope. Historical handoffs remain retrievable by commit; superseded instructions are not active assignments.
