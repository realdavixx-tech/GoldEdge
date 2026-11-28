import json
import unittest
from types import SimpleNamespace as NS
from goldedge.broker_snapshot import collect, SYMBOLS


class FakeAPI:
    ACCOUNT_TRADE_MODE_DEMO = 0
    __version__ = "fake"

    def __init__(self):
        self.account = NS(trade_mode=0, server="FTMO-Demo", currency="USD",
                          login=123456789, company="Test", leverage=100)
        self.terminal = NS(connected=True, trade_allowed=False,
                           tradeapi_disabled=True, build=1)
        self.selected = []

    def account_info(self):
        return self.account

    def terminal_info(self):
        return self.terminal

    def symbol_select(self, name, enabled):
        self.selected.append(name)
        return enabled

    def symbol_info(self, name):
        return NS(name=name, point=.01, trade_tick_size=.01,
                  trade_contract_size=100, volume_min=.01,
                  volume_max=100, volume_step=.01)


class BrokerSnapshotTests(unittest.TestCase):
    def test_four_symbols_and_no_login(self):
        api = FakeAPI()
        result = collect(api)
        self.assertEqual(set(result["instruments"]), set(SYMBOLS))
        self.assertEqual(api.selected, list(SYMBOLS.values()))
        self.assertNotIn("123456789", json.dumps(result))
        self.assertIn("commission", result["unknown"])

    def test_guard_rejects_unsafe_accounts(self):
        for obj, key, value in (("account", "trade_mode", 2),
                                ("account", "server", "Other"),
                                ("account", "currency", "EUR"),
                                ("terminal", "connected", False),
                                ("terminal", "trade_allowed", True),
                                ("terminal", "tradeapi_disabled", False)):
            with self.subTest(key=key):
                api = FakeAPI()
                setattr(getattr(api, obj), key, value)
                with self.assertRaises(RuntimeError):
                    collect(api)
                self.assertEqual(api.selected, [])

    def test_invalid_specification(self):
        api = FakeAPI()
        api.symbol_info = lambda name: NS(name=name, point=0)
        with self.assertRaises(RuntimeError):
            collect(api)

    def test_unavailable_symbol(self):
        api = FakeAPI()
        api.symbol_select = lambda name, enabled: False
        with self.assertRaises(RuntimeError):
            collect(api)
