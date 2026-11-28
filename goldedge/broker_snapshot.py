"""Read-only FTMO demo contract snapshot; no orders or historical downloads."""
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

SYMBOLS = {"XAUUSD": "XAUUSD", "EURUSD": "EURUSD",
           "US500": "US500.cash", "US100": "US100.cash"}
FIELDS = ("digits", "point", "trade_tick_size", "trade_tick_value",
          "trade_tick_value_profit", "trade_tick_value_loss",
          "trade_contract_size", "volume_min", "volume_max", "volume_step",
          "volume_limit", "currency_base", "currency_profit", "currency_margin",
          "trade_calc_mode", "trade_mode", "trade_exemode", "filling_mode",
          "order_mode", "trade_stops_level", "trade_freeze_level",
          "margin_initial", "margin_maintenance", "swap_mode", "swap_long",
          "swap_short", "swap_rollover3days", "spread_float")


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def checked_account(api):
    account, terminal = api.account_info(), api.terminal_info()
    if account is None or terminal is None:
        raise RuntimeError("Account or terminal unavailable")
    if (not terminal.connected or account.trade_mode != api.ACCOUNT_TRADE_MODE_DEMO
            or account.server != "FTMO-Demo" or account.currency != "USD"):
        raise RuntimeError("Expected connected FTMO-Demo USD demo account")
    if terminal.trade_allowed or not terminal.tradeapi_disabled:
        raise RuntimeError("Disable terminal and external Python trading first")
    return account, terminal


def scalar(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def collect(api):
    account, terminal = checked_account(api)
    started = utc_now()
    instruments = {}
    for canonical, symbol in SYMBOLS.items():
        if not api.symbol_select(symbol, True):
            raise RuntimeError(f"Cannot select {symbol}")
        info = api.symbol_info(symbol)
        if info is None or info.name != symbol:
            raise RuntimeError(f"Missing specification: {symbol}")
        fields = {key: scalar(getattr(info, key, None)) for key in FIELDS}
        for key in ("point", "trade_tick_size", "trade_contract_size",
                    "volume_min", "volume_max", "volume_step"):
            value = fields[key]
            if not isinstance(value, (int, float)) or value <= 0:
                raise RuntimeError(f"Invalid {symbol}: {key}")
        if fields["volume_min"] > fields["volume_max"]:
            raise RuntimeError(f"Invalid {symbol}: volume bounds")
        instruments[canonical] = {"symbol": symbol, "observed_utc": utc_now(),
                                  "specification": fields}
    end_account, _ = checked_account(api)
    if end_account.login != account.login or end_account.server != account.server:
        raise RuntimeError("Account changed during snapshot")
    return {"schema_version": 1, "purpose": "execution_calibration_only",
            "started_utc": started, "finished_utc": utc_now(),
            "server": account.server, "company": account.company,
            "currency": account.currency, "leverage": account.leverage,
            "terminal_build": terminal.build, "mt5_version": api.__version__,
            "python_version": sys.version.split()[0],
            "instruments": instruments,
            "unknown": ["commission", "session_hours", "realized_slippage",
                        "execution_latency", "dividend_adjustments"],
            "notes": "Contract snapshot only; zero tick values and margin fields may be unavailable or context-dependent. No quote sample or execution evidence."}


def main():
    import MetaTrader5 as api
    if not api.initialize():
        raise SystemExit("MT5 initialization failed; open the demo terminal")
    try:
        result = collect(api)
    finally:
        api.shutdown()
    output = Path(__file__).resolve().parents[1] / "local" / "broker"
    output.mkdir(parents=True, exist_ok=True)
    path = output / f"spec-{uuid4().hex}.json"
    payload = json.dumps(result, indent=2, allow_nan=False)
    with path.open("x", encoding="utf-8") as handle:
        handle.write(payload + "\n")
    print(payload)
    print(f"Saved locally: {path}")


if __name__ == "__main__":
    main()
