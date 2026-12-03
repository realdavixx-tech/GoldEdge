# Local OHLC30 exploratory runner

This is a new bounded exploratory implementation of PR99, not a change to the original manifest or qualification decisions. It can run without Codex on the Windows workstation.

- 25 intraday configurations are supported by the adapter, subject to per-bar source integrity and availability. Three D1 gold configurations (03, 06, 28) and two US100 gap configurations (24, 25) are recorded as blocked, not replaced.
- Gold uses the existing manifest-bound daily Parquet archive. US100 and EURUSD use the prior desktop inventory and native/BI5 source checks. US100 inventory SHA is pinned; EURUSD inventory SHA is bound at run time, not independently reconciled against an earlier registry hash. The actual read-source bytes are fingerprinted. No downloads.
- Use provisional weekdays for gold and EURUSD, with known dated gold closure segments; use existing full Nasdaq session calendar for US100. Unknown holidays/news/cash adjustments and quote gaps remain limitations; do not claim historical provider calendar or FTMO readiness.
- Use 10-second edge and 60-second internal freshness gates on each bar. Retain null scheduled bars. Cache all available instrument/timeframe grids before performance. Use the existing causal evaluator and the same scenario-independent stop screen and lot sizing. Base and stress paths run separately, without intraday position stacking.
- Opening/closing sampled equity is a proxy, not the full adverse intrabar path. Matched long uses candidate entry/exit modeled clocks/marks. Interior trigger marks are inferred from the modeled bracket, not observed tick fills. Missing held bars, overnight carry and unresolved terminal exposure remain explicit. No financing is inferred for accidental carry; such paths are not shortlist eligible.
- Descriptive shortlist criteria are frozen in the runner before access to returns. Every configuration remains accounted for. The shortlist may be empty. No formal validation or broker/account claim.

Run with acquisition workers stopped. A separate worktree avoids overwriting any unfinished local Codex changes. Example from PowerShell:

    git -C C:\GoldEdge fetch origin
    git -C C:\GoldEdge worktree add --detach C:\GoldEdge-ohlc-manual origin/research/ohlc-screen-30-local-runner
    Set-Location C:\GoldEdge-ohlc-manual
    & C:\GoldEdge\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_ohlc*.py' -v
    & C:\GoldEdge\.venv\Scripts\python.exe -u -m goldedge.ohlc_screen --local C:\GoldEdge\local --output C:\GoldEdge\local\ohlc-screen-30-manual-001 --confirm-authorized

Run the full regression suite too before market replay. If an interrupted run is resumed with the exact same code and source/cache identity, completed trial artifacts are verified and reused. An input freeze mismatch, code change or integrity error requires review rather than silently mixing attempts. The runner now uses 21 independent instrument/year archive jobs (all timeframes per read), followed by up to 25 independent full-trial jobs. Yearly bar chunks and per-trial artifacts are hash checked and cached. The parent merges calendar order before calculating indicators and owns registry commits. No account path is partitioned; no GPU or approximate arithmetic is used. Integrity failures stop the invocation for review. Worker crashes may leave unfinished artifacts; ensure prior workers have stopped before resuming the same frozen attempt. No measured speed improvement yet. No historical run or local Windows validation performed by the chat author.

## CPU scaling

On a 32-thread workstation start with eight archive processes and two native threads per process, and 16 single-native-thread replay processes. The archive stage has 21 jobs, and actual disk/decompression limits can differ from replay scaling. Oversubscribing native thread pools is disallowed by the CLI. Benchmark actual replay code on invented data before accessing historical outcomes:

    & C:\GoldEdge\.venv\Scripts\python.exe -u -m goldedge.ohlc_benchmark --days 520 --workers 1 4 8 12 16 24

The benchmark includes spawn, JSON loading, both scenarios and CSV writing; verifies exact result and artifact hashes across worker counts. It does not measure historical archive I/O or guarantee the same speedup there. Use the fastest measured trial-worker count; default 16 is only a starting point. The full historical run prints archive and trial elapsed times and writes phase totals. Worker settings are not economic parameters and may be changed on resume; code/manifest/source cache identity must be unchanged. The cache/provenance format differs from the original sequential revision, so do not reuse an output directory created by the earlier code. Use a new directory if that code was already run; retain earlier evidence and do not rerun completed historical outcomes simply for speed. 
