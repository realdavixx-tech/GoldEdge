# MARKET-BEHAVIOR-001

One fixed exploratory scan on the original M15 caches. 378 gold, 1242 US100, 252 EURUSD comparisons = 1872. All clock-compatible states and both directions, including empty cells. See the registered JSON plan for exact feature, cost and ranking rules. The scan does not simulate trades or risk. Weekly-cluster normal p-values and Bonferroni correction are approximate diagnostics, not proof of significance; repeated discovery and cross-week dependence remain. The economic shortlist is separate from corrected support. Data availability and clock-window constraints remain; no actual spread calibration, reserved access, or orders.

Run from the primary checkout with the central registry after tests pass:

    $env:GOLDEDGE_REGISTRY_DB = 'C:\GoldEdge\local\registry.sqlite3'
    & .\.venv\Scripts\python.exe -m unittest discover -s tests -p test_market_behavior.py -v
    & .\.venv\Scripts\python.exe -u -m goldedge.market_behavior --source C:\GoldEdge\local\ohlc-screen-30-manual-001 --output C:\GoldEdge\local\market-behavior-001 --workers 3 --confirm-authorized

Three independent instrument jobs; no reason to spawn 12 processes for this grouping. No measured local performance yet. This PR depends on PR110 for source verification and clock helpers. Preserve original runs; new output directory only.
