"""Synthetic tests only; never open local market files."""
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal

from goldedge.execution import Quote
from goldedge.price_action_execution import ExecutionConfig
from goldedge.price_action_session import SessionClock, SessionReplay
from test_price_action_engine import Feed


def config(**kwargs):
    args = dict(entry_latency_ms=0, exit_latency_ms=0,
                entry_window_ms=1000, slippage_pipettes=1,
                commission_per_side_pips=Decimal("0.25"))
    args.update(kwargs)
    return ExecutionConfig(**args)


def clock(entry_start=6000000, entry_end=6100000):
    return SessionClock(0, entry_start, entry_end, 6110000, 6120000)


def prepared(family="DD", session=None, policy="all_updates",
             direction=1, **kwargs):
    f = Feed(direction=direction)
    f.engine = SessionReplay(config(**kwargs), session or clock(),
                             family, policy)
    f.arm()
    return f


class SessionReplayTests(unittest.TestCase):

    def test_isolated_families(self):
        for family, expected in (("DD", "BV010-S01"), ("FB", "BV010-S02")):
            with self.subTest(family=family):
                f = prepared(family)
                event = f.event(11039)
                self.assertIsNotNone(event.dd)
                self.assertTrue(event.fb.accepted)
                self.assertEqual(f.engine.pending_entry.strategy_id, expected)
                self.assertEqual(f.engine.pending_entry.observed_labels, (expected,))

    def test_entry_start_inclusive(self):
        f = prepared()
        f.engine.clock = clock(entry_start=f.ts)
        f.event(11039)
        self.assertIsNotNone(f.engine.pending_entry)

    def test_entry_end_exclusive(self):
        f = prepared()
        f.engine.clock = clock(entry_end=f.ts)
        f.event(11039)
        self.assertIsNone(f.engine.pending_entry)
        self.assertEqual(f.engine.outside_window_signals, 1)

    def test_before_entry_window_consumed_not_retroactive(self):
        f = prepared()
        f.engine.clock = clock(entry_start=f.ts+1)
        f.event(11039)
        self.assertIsNone(f.engine.pending_entry)
        f.event(11040)
        self.assertIsNone(f.engine.pending_entry)

    def test_session_exit_later_than_clock_plus_latency(self):
        for direction in (1, -1):
            with self.subTest(direction=direction):
                f = prepared(direction=direction, exit_latency_ms=250)
                f.event(11039)
                f.event(11040)
                f.ts = f.engine.clock.exit_ms
                f.event(11040)
                self.assertEqual(len(f.engine.trades), 0)
                f.ts += 249
                f.event(11040)
                t = f.engine.trades[0]
                self.assertEqual(t.reason, "session_exit")
                self.assertEqual(t.exit_ms, f.engine.clock.exit_ms+250)
                self.assertEqual(t.net_pips, Decimal("-0.7"))
                self.assertTrue(f.engine.finish().complete_accounting)

    def test_session_target_competition_retained(self):
        f = prepared()
        f.event(11039)
        f.event(11040)
        f.ts = f.engine.clock.exit_ms
        f.event(11051)
        t = f.engine.trades[0]
        self.assertEqual(t.reason, "target")
        self.assertEqual(t.competing_market_exit, "session_exit")

    def test_pending_technical_exit_precedes_scheduled(self):
        f = prepared(exit_latency_ms=250)
        f.event(11039)
        f.event(11040)
        f.event(11035)
        f.ts = f.engine.clock.exit_ms+250
        f.event(11034)
        self.assertEqual(f.engine.trades[0].reason, "technical_tip")

    def test_price_change_chart_keeps_raw_gap_clock(self):
        s = SessionReplay(config(max_gap_ms=60000), clock(),
                          "DD", "price_changes")
        for seq, ts in enumerate((0, 30000, 60000, 90000)):
            s.step(Quote(ts, 1.1, 1.1), seq)
        self.assertEqual(s.raw_events, 4)
        self.assertEqual(s.chart_events, 1)
        self.assertEqual(len(s.signals.gap_log), 0)
        s.step(Quote(90001, 1.1001, 1.1001), 4)
        self.assertEqual(s.signals.engine.context.builder.partial.count, 2)
        s.step(Quote(150002, 1.1001, 1.1001), 5)
        self.assertEqual(len(s.signals.gap_log), 1)
        self.assertEqual(s.chart_events, 3)
        self.assertEqual(s.signals.engine.context.builder.partial.count, 1)

    def test_unchanged_raw_quote_can_fill_entry(self):
        f = prepared()
        f.event(11039)
        # Switch policy only in this isolated test, after the synthetic
        # chart has armed; the next identical quote is not a chart event.
        f.engine.event_policy = "price_changes"
        count = f.engine.chart_events
        f.event(11039)
        self.assertIsNotNone(f.engine.position)
        self.assertEqual(f.engine.chart_events, count)

    def test_terminal_position_not_zeroed(self):
        f = prepared()
        f.event(11039)
        f.event(11040)
        result = f.engine.finish()
        self.assertFalse(result.complete_accounting)
        self.assertIsNotNone(result.terminal_position)
        self.assertEqual(result.trades, ())
        with self.assertRaises(ValueError):
            f.event(11051)

    def test_gap_censored_trade_remains_incomplete(self):
        f = prepared()
        f.event(11039)
        f.event(11040)
        f.engine.config = config(max_gap_ms=1000)
        f.engine.signals.max_gap_ms = 1000
        f.ts += 1001
        f.event(11051)
        result = f.engine.finish()
        self.assertEqual(len(result.censored_positions), 1)
        self.assertFalse(result.complete_accounting)
        self.assertEqual(result.trades, ())

    def test_discovery_boundaries_and_dst(self):
        for day, utc_hour in ((date(2015, 1, 2), 8),
                              (date(2021, 7, 1), 7)):
            c = SessionClock.london_discovery(day)
            stamp = datetime.fromtimestamp(c.entry_start_ms/1000, timezone.utc)
            self.assertEqual((stamp.hour, stamp.minute), (utc_hour, 30))
        for day in (date(2014, 12, 31), date(2022, 1, 3),
                    date(2024, 1, 2), date(2021, 1, 2)):
            with self.assertRaises(ValueError):
                SessionClock.london_discovery(day)

    def test_outside_session_and_entry_service_rejected(self):
        s = SessionReplay(config(), clock(), "DD")
        with self.assertRaises(ValueError):
            s.step(Quote(s.clock.end_ms, 1.1, 1.1), 0)
        self.assertEqual(s.raw_events, 0)
        with self.assertRaises(ValueError):
            SessionReplay(config(entry_window_ms=10001), clock(), "DD")


if __name__ == "__main__":
    unittest.main()
