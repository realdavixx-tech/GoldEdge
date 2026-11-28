# JForex import pilot

2026-11-28 user reports MARKET-003 direct BI5 attempt ab23939c-0bba-4b03-961d-1957de662296: first request HTTP 429 without Retry-After, 447 deferred, zero downloads. Preserve result. Do not circumvent throttling. User subsequently exported XAU/USD using official JForex Historical Data Manager. Initial EET file 6,005,312 bytes; replacement export explicitly Time (UTC),Ask,Bid,AskVolume,BidVolume. Sample first UTC timestamp 2015-02-10 02:00:00.039. Full file not yet inspected. User attests permission for intended data use; not independently verified.

Run from repository root after tests:
```powershell
.\.venv\Scripts\python.exe -m goldedge.jforex_import "local/jforex/utc/XAUUSD_Ticks_2015.02.10_2015.02.11.csv"
```

Original file retained unchanged by importer; report includes its checksum. Canonical bid/ask CSVs for scheduled hours only under local/jforex-staged. No network, no holdout access. Volume remains in original export. Conflicting staged content is rejected. Import assumes source file is not modified concurrently. Large continuous exports should be partitioned before import; current hash reads entire input into memory. Index filename mappings are provisional until verified in UI. Source metadata and full MARKET-003 qualification remain separate; no merging BI5 and JForex series or interpreting outcome before qualification. Bulk export via official supported mechanism remains to be investigated.
