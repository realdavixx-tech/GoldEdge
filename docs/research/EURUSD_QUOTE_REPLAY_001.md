# EURUSD-QUOTE-REPLAY-001

Paired cost audit of every original EURUSD market-behavior condition (252). Separate frozen implementation adapted from US100 replay, no original code/results changed. Exact historical M15 bar reconstruction and year-source hashes, original cohort counts and gross return parity required. Actual historical Dukascopy bid/ask endpoints are not historical FTMO fills. Current FTMO demo commission and four-day observed spread are scenario assumptions; stress doubles historical endpoint spreads or current P95, doubles modeled slippage, and retains verified commission and rounding. 504-test within-replay Bonferroni diagnostic, not independent evidence. No reserved data or orders.

    Set-Location C:\GoldEdge
    $env:GOLDEDGE_REGISTRY_DB = 'C:\GoldEdge\local\registry.sqlite3'
    & .\.venv\Scripts\python.exe -m unittest discover -s tests -p test_eurusd_quote_replay.py -v
    & .\.venv\Scripts\python.exe -u -m goldedge.eurusd_quote_replay --local C:\GoldEdge\local --source C:\GoldEdge\local\ohlc-screen-30-manual-001 --baseline C:\GoldEdge\local\market-behavior-001 --output C:\GoldEdge\local\eurusd-quote-replay-001 --workers 7 --confirm-authorized

New output only. Seven independent archive-year workers, one parent registry writer. Local runtime not measured.
