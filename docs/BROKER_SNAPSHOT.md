# FTMO broker calibration — contract snapshot

2026-11-28: user verified the FTMO-Demo USD demo account (100,000 balance, 1:100 leverage), MT5 build 6361, Python 3.13.17, MetaTrader5 5.0.6231 and NumPy 2.5.5. Terminal trading allowed=False and external API trading disabled=True. Four broker symbols confirmed: XAUUSD, EURUSD, US500.cash, US100.cash.

Windows-only optional dependencies:
```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: MetaTrader5==5.0.6231 numpy==2.5.5
.\.venv\Scripts\python.exe -m goldedge.broker_snapshot
```

Keep the terminal connected to the demo account with both trading protections enabled. The scanner selects symbols in Market Watch and reads contract fields; it has no order functionality. It saves a uniquely named JSON under ignored local/broker/ and prints the same allowlisted metadata without account login. It refuses unexpected accounts or invalid core specifications. No market quote sample is collected.

Reference: https://www.mql5.com/en/docs/python_metatrader5/mt5symbolinfo_py and https://www.mql5.com/en/docs/python_metatrader5/mt5terminalinfo_py

Limitations: commission, exact trading sessions, actual fills, execution latency and dividend adjustments require separate evidence. Tick values and margin fields may be zero or context-dependent. Recheck when markets are open. Treat this as a point-in-time broker snapshot, not historical costs or evidence of a profitable strategy. Keep forward calibration separate from sealed historical evaluation. Next: review the actual snapshot, then preregister a prospective quote capture schedule and QA rules before collecting representative samples.
