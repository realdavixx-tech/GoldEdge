import unittest
from datetime import date, datetime, timezone
from goldedge.qa_sessions import classify, local_to_utc, holiday_name

class SessionTests(unittest.TestCase):
    def test_dst_midnight(self):
        self.assertEqual(local_to_utc(date(2019,11,3),0).hour,4)
        self.assertEqual(local_to_utc(date(2019,11,3),18).hour,23)
        self.assertEqual(local_to_utc(date(2019,3,10),0).hour,5)
        self.assertEqual(local_to_utc(date(2019,3,10),18).hour,22)

    def test_settlement_and_residual(self):
        a=datetime.fromisoformat("2019-07-08T20:59:50+00:00")
        b=datetime.fromisoformat("2019-07-08T22:00:10+00:00")
        r=classify(a,b)
        self.assertEqual(r["reference_schedule_overlap_seconds"]["regular_settlement_candidate"],3600)
        self.assertEqual(r["outside_reference_schedule_seconds"],20)

    def test_dated_closure(self):
        a=datetime.fromisoformat("2017-01-16T17:30:00+00:00")
        b=datetime.fromisoformat("2017-01-16T23:00:00+00:00")
        r=classify(a,b)
        self.assertEqual(r["reference_schedule_overlap_seconds"]["dated_provider_schedule"],19800)
        self.assertEqual(r["outside_reference_schedule_seconds"],0)

    def test_weekend_dst(self):
        a=datetime.fromisoformat("2019-11-01T21:00:00+00:00")
        b=datetime.fromisoformat("2019-11-03T23:00:00+00:00")
        r=classify(a,b)
        self.assertEqual(r["outside_reference_schedule_seconds"],0)
        self.assertEqual(r["reference_schedule_overlap_seconds"]["regular_weekend_candidate"],180000)

    def test_observed_holiday(self):
        self.assertIsNotNone(holiday_name(date(2021,7,5)))
        self.assertIsNone(holiday_name(date(2015,5,6)))

    def test_sunday_utc_not_full_closure(self):
        a=datetime(2019,7,7,tzinfo=timezone.utc)
        b=datetime(2019,7,8,tzinfo=timezone.utc)
        self.assertEqual(classify(a,b)["outside_reference_schedule_seconds"],7200)
