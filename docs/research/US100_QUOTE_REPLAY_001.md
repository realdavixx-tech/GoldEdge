# US100-QUOTE-REPLAY-001

Paired cost audit of all original 1242 US100 conditions. Source year hashes, exact midpoint bars, original event counts and gross returns must agree before results are accepted. Actual historical Dukascopy bid/ask endpoints are not actual historical FTMO fills. The current FTMO demo zero commission and four-day observed spread are explicitly scenario assumptions. Both historical and current spread overlay retain modeled slippage and conservative rounding. No protective stops or portfolio simulations; same conditional complete-bar sampling as original. No reserved data, orders or changed earlier evidence.

    Set-Location C:\GoldEdge
    $env:GOLDEDGE_REGISTRY_DB = 'C:\GoldEdge\local\registry.sqlite3'
    & .\.venv\Scripts\python.exe -m unittest discover -s tests -p test_us100_quote_replay.py -v
    & .\.venv\Scripts\python.exe -u -m goldedge.us100_quote_replay --local C:\GoldEdge\local --source C:\GoldEdge\local\ohlc-screen-30-manual-001 --baseline C:\GoldEdge\local\market-behavior-001 --output C:\GoldEdge\local\us100-quote-replay-001 --workers 7 --confirm-authorized

New output only. Seven independent archive-year workers, one parent registry writer. Verify tests first. No local historical runtime measured yet.
