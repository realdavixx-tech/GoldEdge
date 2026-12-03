"""Synthetic tests for the blocked BOOK-010 discovery runner."""
import unittest
from dataclasses import replace
from datetime import date
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import polars as pl

from goldedge.execution import Quote
from goldedge.price_action_discovery_data import (
    DayInput, MISSING_DATES, weekdays, day_path, decode_day,
    checked_path, inventory_hash,
)
from goldedge.price_action_discovery import (
    variants, day_record, summarize, write_new, run_discovery,
    ordered_day_results, encode,
)
from goldedge.price_action_session import SessionClock
from test_price_action_engine import Feed
from test_price_action_session import config, clock


DAY = date(2015, 1, 2)


def fixture(ts=None, bid=None, ask=None):
    c = SessionClock.london_discovery(DAY)
    ts = ts if ts is not None else [c.start_ms, c.start_ms+10]
    bid = bid if bid is not None else [1.1, 1.10001]
    ask = ask if ask is not None else [1.10003, 1.10004]
    frame = pl.DataFrame({
        "timestamp_utc": pl.Series(ts, dtype=pl.Int64).cast(pl.Datetime("ms", "UTC")),
        "bid": bid, "ask": ask, "bid_volume": [1.0, 1.0],
        "ask_volume": [1.0, 1.0],
    })
    buf = BytesIO()
    frame.write_parquet(buf)
    payload = buf.getvalue()
    entry = DayInput(DAY, sha256(payload).hexdigest(),
                     len(ts), len(payload), ts[0], ts[-1])
    return payload, entry


class Collector:
    def __init__(self):
        self.quotes = []

    def step(self, quote, seq):
        if seq != len(self.quotes):
            raise AssertionError("Unexpected synthetic sequence")
        self.quotes.append(quote)


def synthetic_day(close=True, target=False, direction=1):
    f = Feed(direction=direction)
    c = Collector()
    f.engine = c
    # Reuse the already qualified Gate 0/1 trading fixture and
    # its 120-second gap policy. These tests isolate accounting;
    # exact 60-second gap boundaries have separate clock tests.
    f.arm()
    f.event(11039)
    f.event(11040)
    if target:
        f.event(11051)
    if close:
        f.ts = clock().exit_ms
        f.event(11040)
    return c.quotes


def primary(direction_family="DD"):
    v = next(v for v in variants() if v.name == direction_family+"-primary")
    return replace(v, config=config(max_gap_ms=120000))


class DiscoveryTests(unittest.TestCase):

    def test_exact_weekday_denominator(self):
        days = tuple(weekdays())
        self.assertEqual(len(days), 1827)
        self.assertEqual(len(MISSING_DATES), 11)
        self.assertEqual(len(set(days)-MISSING_DATES), 1816)
        self.assertEqual(days[0], date(2015, 1, 1))
        self.assertEqual(days[-1], date(2021, 12, 31))

    def test_no_reserved_paths(self):
        for d in (date(2014, 12, 31), date(2022, 1, 3),
                  date(2024, 1, 2), date(2027, 1, 1)):
            with self.assertRaises(ValueError):
                day_path(d)

    def test_verified_byte_buffer_decodes(self):
        payload, entry = fixture()
        quotes = decode_day(payload, entry)
        self.assertEqual(len(quotes), 2)
        self.assertEqual(quotes[0], Quote(entry.first_ms, 1.1, 1.10003))
        self.assertEqual(quotes[-1].ts, entry.last_ms)
        expected = sha256(f"{DAY}|{entry.digest}|2\n".encode()).hexdigest()
        self.assertEqual(inventory_hash([entry]), expected)

    def test_tampered_bytes_rejected(self):
        payload, entry = fixture()
        with self.assertRaises(ValueError):
            decode_day(payload+b"x", entry)

    def test_duplicate_clock_rejected(self):
        t = SessionClock.london_discovery(DAY).start_ms
        payload, entry = fixture(ts=[t, t])
        with self.assertRaises(ValueError):
            decode_day(payload, entry)

    def test_outside_session_rejected(self):
        t = SessionClock.london_discovery(DAY).start_ms
        payload, entry = fixture(ts=[t-1, t])
        with self.assertRaises(ValueError):
            decode_day(payload, entry)

    def test_off_grid_and_crossed_quote_rejected(self):
        for bid, ask in (
            ([1.100001, 1.1], [1.10003, 1.10004]),
            ([1.2, 1.1], [1.10003, 1.10004]),
        ):
            with self.subTest(bid=bid):
                payload, entry = fixture(bid=bid, ask=ask)
                with self.assertRaises(ValueError):
                    decode_day(payload, entry)

    def test_matrix_has_fixed_scope(self):
        matrix = variants()
        self.assertEqual(len(matrix), 14)
        self.assertEqual(len({v.name for v in matrix}), 14)
        for family in ("DD", "FB"):
            rows = {v.name.split("-")[1]: v for v in matrix if v.family == family}
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows["primary"].config.max_gap_ms, 60000)
            self.assertEqual(rows["gap120"].config.max_gap_ms, 120000)
            self.assertEqual(rows["price_changes"].chart_policy, "price_changes")
            self.assertEqual(rows["stress"].config.slippage_pipettes, 5)
            self.assertEqual(rows["primary"].config.commission_per_side_pips,
                             Decimal("0.25"))

    def test_release_fails_before_any_reads(self):
        with patch("goldedge.price_action_discovery.verify_inventory") as verify:
            with self.assertRaisesRegex(RuntimeError, "not released"):
                run_discovery("nonexistent", "synthetic")
            verify.assert_not_called()

    def test_single_flag_cannot_release(self):
        with patch("goldedge.price_action_discovery.HISTORICAL_RELEASED", True):
            with self.assertRaisesRegex(RuntimeError, "Registry-bound"):
                run_discovery("nonexistent", "synthetic")

    def test_missing_and_no_context_days_not_zeroed(self):
        v = primary()
        missing = day_record(DAY, v, (), clock())
        self.assertEqual(missing["status"], "missing")
        self.assertIsNone(missing["net_usd"])
        insufficient = day_record(DAY, v, (
            Quote(0, 1.1, 1.1),
            Quote(clock().exit_ms, 1.1, 1.1),
        ), clock())
        self.assertEqual(insufficient["status"], "insufficient_context")
        self.assertIsNone(insufficient["net_usd"])

    def test_closed_day_marks_costs_and_family(self):
        for direction in (1, -1):
            with self.subTest(direction=direction):
                quotes = synthetic_day(direction=direction)
                record = day_record(DAY, primary(), quotes, clock())
                self.assertEqual(record["status"], "observed_complete")
                self.assertEqual(record["closed_trades"], 1)
                self.assertEqual(record["net_usd"], Decimal("-7"))
                self.assertEqual(record["observed_trough_pips"], Decimal("-0.7"))
                self.assertEqual(record["long_matched_usd"], Decimal("-7"))
                self.assertEqual(record["session"]["trades"][0]["reason"], "session_exit")

    def test_target_and_incomplete_day_aggregation(self):
        v = primary()
        winner = day_record(DAY, v, synthetic_day(target=True), clock())
        loser = day_record(DAY, v, synthetic_day(), clock())
        unresolved = day_record(DAY, v, synthetic_day(close=False), clock())
        self.assertEqual(winner["net_usd"], Decimal("95"))
        self.assertEqual(unresolved["status"], "incomplete")
        self.assertIsNone(unresolved["net_usd"])
        result = summarize([winner, unresolved, loser])
        self.assertEqual(result["complete_day_net_usd"], Decimal("88"))
        self.assertEqual(result["complete_day_trades"], 2)
        self.assertEqual(result["complete_day_count"], 2)
        self.assertFalse(result["full_path_complete"])
        self.assertFalse(result["promotion_allowed"])

    def test_primary_60s_trading_and_cost_parity(self):
        # Uniformly compress the qualified 120s fixture AND its
        # session clock. All raw gaps become shorter than 60s;
        # the 90-minute context still fits and geometry is unchanged.
        old = clock()
        def compress(t):
            return t*99//100
        session = SessionClock(*(compress(t) for t in (
            old.start_ms, old.entry_start_ms, old.entry_end_ms,
            old.exit_ms, old.end_ms
        )))
        for direction in (1, -1):
            with self.subTest(direction=direction):
                quotes = tuple(Quote(compress(q.ts), q.bid, q.ask)
                               for q in synthetic_day(direction=direction))
                self.assertLessEqual(max(b.ts-a.ts for a, b in
                                         zip(quotes, quotes[1:])), 60000)
                v = replace(primary(), config=config(max_gap_ms=60000))
                result = day_record(DAY, v, quotes, session)
                self.assertEqual(result["status"], "observed_complete")
                self.assertEqual(result["closed_trades"], 1)
                self.assertEqual(result["net_usd"], Decimal("-7"))

    def test_ordered_worker_evidence_parity(self):
        with TemporaryDirectory() as d:
            root = Path(d).resolve()
            payload, entry = fixture()
            path = root/day_path(entry.day)
            path.parent.mkdir(parents=True)
            path.write_bytes(payload)
            tasks = [(root, DAY, entry),
                     (root, date(2015, 1, 5), None)]
            serial = list(ordered_day_results(tasks, 1))
            parallel = list(ordered_day_results(tasks, 2))
            self.assertEqual([x[0] for x in serial], [x[0] for x in parallel])
            self.assertEqual([encode(x[1]) for x in serial],
                             [encode(x[1]) for x in parallel])

    def test_no_overwriting_evidence(self):
        with TemporaryDirectory() as d:
            p = Path(d)/"day.json"
            digest = write_new(p, {"net": Decimal("1.2")})
            self.assertEqual(sha256(p.read_bytes()).hexdigest(), digest)
            with self.assertRaises(FileExistsError):
                write_new(p, {"net": Decimal("0")})
            self.assertEqual(sha256(p.read_bytes()).hexdigest(), digest)

    def test_checked_path_stays_in_root(self):
        with TemporaryDirectory() as d:
            root = Path(d).resolve()
            p = root/"test.json"
            p.write_text("{}")
            self.assertEqual(checked_path(root, Path("test.json")), p)
            with self.assertRaises(FileNotFoundError):
                checked_path(root, Path("missing.json"))
            with self.assertRaises(ValueError):
                checked_path(root, p)
            with self.assertRaises(ValueError):
                checked_path(root, Path("..")/"test.json")


if __name__ == "__main__":
    unittest.main()
