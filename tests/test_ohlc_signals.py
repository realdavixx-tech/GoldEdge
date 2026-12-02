import copy
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from goldedge.ohlc_signals import MANIFEST, evaluate_trial, load_trials, trial_digest


def bar(o, h, low, c, index, **anchors):
    return {"O": o, "H": h, "L": low, "C": c, "session_bar": index, **anchors}


class OHLCSignalsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trials = load_trials()

    def test_fixed_budget_and_causal_prefix_for_every_row(self):
        self.assertEqual(len(self.trials), 30)
        self.assertEqual(Counter(t["instrument"] for t in self.trials.values()),
                         {"XAUUSD": 12, "US100": 14, "EURUSD": 4})
        self.assertEqual(len({trial_digest(t) for t in self.trials.values()}), 30)
        self.assertEqual(sum(t["timeframe"] == "D1" for t in self.trials.values()), 3)
        intraday = [bar(100, 103, 99, 101 + i % 3 / 2, i % 12 + 1,
                        session_open=100, prior_close=110) for i in range(168)]
        daily = [{**row, "session_bar": 1} for row in intraday]
        for identifier, trial in self.trials.items():
            with self.subTest(trial=identifier):
                bars = daily if trial["timeframe"] == "D1" else intraday
                decisions = evaluate_trial(trial, bars)
                self.assertIsNotNone(decisions[140]["stop_distance"])
                self.assertEqual(decisions[:145], evaluate_trial(trial, bars[:145]))

    def test_inside_breakout_and_contrary_direction_are_symmetric(self):
        trial = self.trials["OHLC30-19"]
        rows = [bar(80 + i, 81 + i, 79 + i, 80 + i, i % 6 + 1) for i in range(24)]
        rows += [bar(105, 107, 103, 105, 1), bar(105, 106, 104, 105, 2), bar(106, 109, 105, 108, 3)]
        action = evaluate_trial(trial, rows)[-1]
        self.assertEqual(action["entry_side"], 1)
        expected_atr = (11 * 2 + 4 + 2 + 4) / 14
        self.assertAlmostEqual(action["stop_distance"], 1.4 * expected_atr)
        mirror = [bar(300-r["O"], 300-r["L"], 300-r["H"], 300-r["C"], r["session_bar"]) for r in rows]
        reverse = evaluate_trial(trial, mirror)[-1]
        self.assertEqual(reverse["entry_side"], -1)
        self.assertAlmostEqual(reverse["stop_distance"], action["stop_distance"])
        rows[-2]["H"] = 107
        self.assertEqual(evaluate_trial(trial, rows)[-1]["entry_side"], 0)

    def test_missing_bar_blocks_entry_and_invalid_bar_is_rejected(self):
        trial = self.trials["OHLC30-07"]
        bars = [bar(100, 102, 99, 101, i % 12 + 1) for i in range(60)]
        bars[-2] = bar(None, None, None, None, 11)
        self.assertIsNone(evaluate_trial(trial, bars)[-1]["stop_distance"])
        bars[-2]["C"] = 100
        with self.assertRaisesRegex(ValueError, "Invalid OHLC"):
            evaluate_trial(trial, bars)

    def test_gap_reclaim_uses_prior_regular_close_and_triggers_signal_exit(self):
        trial = self.trials["OHLC30-25"]
        bars = [bar(100, 101, 99, 100, i % 12 + 1) for i in range(24)]
        bars += [bar(96, 98, 96, 97, 1, session_open=96, prior_close=100)]
        self.assertEqual(evaluate_trial(trial, bars)[-1]["entry_side"], 1)
        bars[-1]["prior_close"] = None
        self.assertIsNone(evaluate_trial(trial, bars)[-1]["entry_side"])
        bars[-1]["prior_close"] = 100
        bars += [bar(97, 101, 97, 100, 2, session_open=96, prior_close=100)]
        self.assertTrue(evaluate_trial(trial, bars)[-1]["exit_long"])

    def test_manifest_rejects_duplicate_recipe_unused_parameter_and_partition_change(self):
        original = json.loads(MANIFEST.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "manifest.json"
            for kind, expected in (("duplicate", "Duplicate configuration"),
                                   ("unused", "Unused parameters"),
                                   ("partition", "discovery bounds")):
                with self.subTest(kind=kind):
                    spec = copy.deepcopy(original)
                    if kind == "duplicate":
                        spec["trials"][-1] = {**spec["trials"][0], "id": "OHLC30-30"}
                    elif kind == "unused":
                        spec["trials"][0]["params"]["unused"] = 5
                    else:
                        spec["date_limits_utc"]["end_exclusive"] = "2024-01-01T00:00:00Z"
                    path.write_text(json.dumps(spec), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, expected):
                        load_trials(path)


if __name__ == "__main__":
    unittest.main()
