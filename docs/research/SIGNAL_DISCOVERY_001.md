# SIGNAL-DISCOVERY-001

A separate exploratory study after OHLC30, not a rerun or a modified trading strategy. The registered plan is experiments/signal-discovery-001.json. Reuses the exact uploaded report and its bound cached OHLC inputs, 2015–2021 only. Twenty-five original signal families plus six new simple directional conditions; compatible fixed horizons 5/15/30/60/120 minutes. Each first clock-eligible signal per day/horizon is retained even when the future is missing. No protective stops or targets, no sizing, no original cost veto. No new data downloads.

The original fixed-cost assumptions are used only as indicative break-even thresholds, not verified historical spreads or actual FTMO fees. Complete bar availability can depend on ticks after entry and exit; these are conditional midpoint observations, not executable fills. The clock-matched control includes other complete days in the same year, including signal days. No statistical independence or out-of-sample claims; all flags are descriptive and may be empty. No post-outcome optimization.

Run from the primary checkout after tests pass, using the existing central registry:

    Set-Location C:\GoldEdge
    $env:GOLDEDGE_REGISTRY_DB = 'C:\GoldEdge\local\registry.sqlite3'
    & .\.venv\Scripts\python.exe -m unittest discover -s tests -p test_signal_discovery.py -v
    & .\.venv\Scripts\python.exe -u -m goldedge.signal_discovery --source C:\GoldEdge\local\ohlc-screen-30-manual-001 --output C:\GoldEdge\local\signal-discovery-001 --workers 12 --confirm-authorized

New output only. Existing output or prior registered attempt is not overwritten; investigate errors rather than blindly rerun. Read leaderboard.csv and report.json, with per-event files for audit. No broker connection, no reserved data.
