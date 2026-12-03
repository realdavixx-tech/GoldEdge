from datetime import UTC, date, datetime, timedelta
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import unittest

from goldedge import ledger
from goldedge.audit import archive, inspect
from goldedge.protocol import HOLDOUT_START, PRAGUE, eligible_training_row, folds
from goldedge.risk import Day, Quote, breach_simulation, loss_breaches, next_fill, pnl_usd

T = datetime(2019, 6, 4, 12, tzinfo=UTC)
DAY = T.date()
ZERO = timedelta(0)


class Quotes(unittest.TestCase):
    def check_csv(self, body):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "quotes.csv"
            path.write_text(body)
            return inspect(path, DAY)

    def test_source_adapter_reads_sides_by_name(self):
        result = self.check_csv("Gmt time,Ask,Bid,AskVolume,BidVolume\n04.06.2019 12:01:00.123,1300.5,1300.2,1,1\n")
        self.assertEqual(result["max_spread_price_units"], "0.3")
        self.assertEqual(result["first_utc"], "2019-06-04T12:01:00.123000+00:00")

    def test_ties_gaps_spread(self):
        r = inspect(ledger.ROOT / "fixtures/synthetic.csv", DAY)
        self.assertEqual((r["rows"],r["same_timestamp_pairs"],r["gaps_over_60s"]), (4,1,1))
        self.assertEqual(D(r["mean_spread_price_units_quote_weighted"]), D(".225"))

    def test_invalid_inputs(self):
        for row in ("2019-06-04T12:00:00Z,NaN,2", "2019-06-04T12:00:00Z,2,1",
                    "2019-06-04T12:00:00,1,2", "2019-06-05T01:00:00Z,1,2",
                    "2019-06-04T12:00:00Z,1,2\n2019-06-04T11:00:00Z,1,2", ""):
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.check_csv("timestamp_utc,bid,ask\n" + row)

    def test_archive_and_tamper(self):
        with TemporaryDirectory() as folder:
            raw = Path(folder)
            src = ledger.ROOT / "fixtures/synthetic.csv"
            key, dest = archive(src, raw)
            self.assertEqual(archive(src, raw), (key, dest))
            dest.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "changed"):
                archive(src, raw)

    def test_holdout_guard(self):
        with self.assertRaisesRegex(ValueError, "discovery"):
            inspect(Path("unopened"), date(2025, 1, 1))


class Causality(unittest.TestCase):
    def test_walk_forward(self):
        periods = list(folds())
        self.assertEqual([(b.year,b.month) for a,b,c in periods], [(2022,1),(2022,7),(2023,1),(2023,7)])
        self.assertEqual(periods[-1][-1], HOLDOUT_START)
        for prev, later in zip(periods, periods[1:]):
            self.assertEqual(prev[-1], later[1])

    def test_purge_and_gap(self):
        a,b,_ = next(folds())
        gap = timedelta(hours=1)
        self.assertTrue(eligible_training_row(a, b-2*gap, a, b, gap))
        self.assertFalse(eligible_training_row(a, b-gap, a, b, gap))
        self.assertFalse(eligible_training_row(a, b, a, b, ZERO))
        self.assertFalse(eligible_training_row(a-gap, a, a, b, ZERO))

    def test_dst_rollover(self):
        for stamp, expected in (("2024-03-30T22:59:59Z",30), ("2024-03-30T23:00:00Z",31),
                                ("2024-03-31T22:00:00Z",1), ("2024-10-27T22:59:59Z",27),
                                ("2024-10-27T23:00:00Z",28)):
            self.assertEqual(datetime.fromisoformat(stamp).astimezone(PRAGUE).day, expected)

    def test_fills_latency_sides_and_future_prefix(self):
        ms = timedelta(milliseconds=1)
        quotes = [Quote(T+i*ms, D(100+i), D(101+i)) for i in range(4)]
        for side, expected in (("buy","103.25"), ("sell","101.75")):
            args = (T, 2*ms, side, D(".25"), 5*ms)
            fill = next_fill(quotes[:3], *args)
            self.assertEqual(fill, (T+2*ms, D(expected)))
            self.assertEqual(fill, next_fill(quotes, *args))
        self.assertIsNone(next_fill(quotes[:1], T, ZERO, "buy", D(0), ms))
        self.assertIsNone(next_fill(quotes[2:], T, ZERO, "buy", D(0), ms))

    def test_costs(self):
        self.assertEqual(pnl_usd("long", D("1500.2"),D("1500"),D(10),D(1),D("-0.5")), D("-3.5"))
        self.assertEqual(pnl_usd("short", D("1500"),D("1500.2"),D(10),D(1),D("-0.5")), D("-3.5"))


class RiskAndJournal(unittest.TestCase):
    def test_midnight_balance_and_equity(self):
        self.assertEqual(loss_breaches(10000000,10200000,9700000), [])
        self.assertEqual(loss_breaches(10000000,10200000,9699999), ["daily"])
        self.assertEqual(loss_breaches(10000000,9100000,8999999), ["total"])
        self.assertEqual(loss_breaches(10000000,10000000,8999999), ["daily","total"])

    def test_block_replay_intraday_and_reproducibility(self):
        args = dict(initial=10000, horizon=3, block=2, paths=500, seed=9)
        bad = Day(10,-501)
        good = Day(5,-1)
        r = breach_simulation([bad,good,good], **args)
        self.assertEqual(r,breach_simulation([bad,good,good], **args))
        key = "paths_with_floor_violation_on_first_breach_day"
        self.assertTrue(0 < r[key]["any"] < 500)
        self.assertEqual(breach_simulation([bad,bad], **args)[key]["daily"], 500)
        self.assertEqual(breach_simulation([good,good], **args)[key]["any"], 0)
        with self.assertRaises(ValueError):
            Day(-10,0)

    def test_journal_cannot_rewrite_result_or_plan(self):
        with TemporaryDirectory() as folder:
            db = Path(folder) / "registry.sqlite3"
            plan = dict.fromkeys(("id","kind","question","inputs","method","decision_rule"), "test")
            ledger.register(plan, db)
            ledger.register(plan, db)
            with self.assertRaises(ValueError):
                ledger.register({**plan,"method":"changed"},db)
            attempt = ledger.start("test",{"seed": 2},db)
            self.assertEqual(list(ledger.history(db))[0]["status"], "unfinished")
            ledger.finish(attempt,"rejected",{"why":"negative"},db)
            with self.assertRaises(sqlite3.IntegrityError):
                ledger.finish(attempt,"accepted",{},db)
            retry = ledger.start("test",{},db)
            ledger.finish(retry,"error",{"error":"missing data"},db)
            self.assertEqual([r["status"] for r in ledger.history(db)], ["rejected","error"])

    def test_tracked_snapshot_cannot_be_opened_as_live_registry(self):
        with self.assertRaises(ValueError):
            ledger.connection(ledger.HISTORICAL_DB)

    def test_one_attempt_guard_is_atomic_and_preserves_history(self):
        with TemporaryDirectory() as folder:
            db = Path(folder) / "registry.sqlite3"
            plan = dict.fromkeys(("id","kind","question","inputs","method","decision_rule"), "once")
            ledger.register(plan, db)
            attempt = ledger.start("once", {}, db, once=True)
            with self.assertRaises(ValueError):
                ledger.start("once", {}, db, once=True)
            ledger.finish(attempt, "rejected", {}, db)
            with self.assertRaises(ValueError):
                ledger.start("once", {}, db, once=True)
            self.assertEqual(len(list(ledger.history(db))), 1)
