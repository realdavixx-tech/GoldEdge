from datetime import date
import unittest

import numpy as np

from goldedge.desktop_qualification import RECORDS
from goldedge.execution import Quote
from goldedge.retail_exploratory import INITIAL, performance
from goldedge.retail_gold_trend_exploratory import Position, SCENARIOS, Trend, fill_quote
from goldedge.retail_us100_exploratory import DIVISOR, SCENARIOS as INDEX_COSTS, anchor, replay_day


class ExploratoryTests(unittest.TestCase):
    def test_seed_and_cross_after_initial_observation(self):
        state = Trend()
        self.assertEqual([state.observe(100.) for _ in range(64)], [0] * 64)
        self.assertEqual(state.observe(110.), 1)
        self.assertEqual(state.observe(80.), -1)

    def test_entry_latency_and_calendar_carry(self):
        q = fill_quote([249, 250, 30_001], [99., 100., 101.], [100., 101., 102.], 0, 250)
        self.assertEqual(q.ts, 250)
        p = Position(date(2021, 3, 26), q, 1, SCENARIOS["base"])
        r = p.liquidate(date(2021, 3, 29), Quote(12_000, 110., 111.), "base", "cross")
        self.assertAlmostEqual(r["financing_usd"], .30)
        self.assertAlmostEqual(r["net_usd"], 8.53)
        self.assertIsNone(fill_quote([30_001], [100.], [101.], 0, 250))

    def test_index_tied_stop_and_delayed_gap(self):
        records = np.zeros(5, dtype=RECORDS)
        records["ms"] = [1_799_999, 1_800_250, 1_800_500, 1_800_500, 1_800_750]
        records["bid"] = np.array([100, 100, 98, 97, 96]) * DIVISOR
        records["ask"] = np.array([101, 101, 99, 98, 97]) * DIVISOR
        self.assertEqual(anchor(records, 1_800_000).ts, 1_799_999)
        result = replay_day(records, [1, 1], 2., 1., INDEX_COSTS["base"])[1]
        self.assertEqual(result["exit"], (1_800_750, 95.75))
        self.assertEqual(result["exit_reason"], "stop_observed")

    def test_metrics_keep_marked_and_realized_distinct(self):
        r = performance([{"exit_day": "2016-01-03", "net_usd": 3.}],
                        [("2015-12-31", INITIAL - 4), ("2016-01-02", INITIAL + 2)])
        self.assertEqual(r["drawdown_usd"], 4)
        self.assertEqual(r["annual"]["2016"]["net_usd"], 6)
        self.assertEqual(r["closed_trade_net_usd"], 3)
