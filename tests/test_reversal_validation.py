import unittest
from datetime import date,datetime,UTC
from goldedge.reversal_validation import windows,schedule,interval,qualified,SPECS,inference

class ReversalValidationTests(unittest.TestCase):
    def test_partition_and_unique_hours(self):
        rows=schedule()
        self.assertEqual(len(rows),len({x["id"] for x in rows}))
        self.assertTrue(all("2022-01-01"<=x["date"]<"2024-01-01" for x in rows))
        with self.assertRaises(ValueError):
            interval("EURUSD",int(datetime(2024,1,1,tzinfo=UTC).timestamp())//3600)

    def test_exact_windows(self):
        for symbol,minutes in (("EURUSD",90),("US100",120)):
            for day,start,end in windows(symbol):
                self.assertEqual(end-start,minutes*60000)
        self.assertNotIn(date(2023,7,3),{d for d,_,_ in windows("US100")})
        self.assertNotIn(date(2022,6,20),{d for d,_,_ in windows("US100")})

    def test_frozen_slots(self):
        self.assertEqual(SPECS["EURUSD"][4:10],(0,3,"bullish","middle",-1,2))
        self.assertEqual(SPECS["US100"][4:10],(15,18,"bearish","high",1,4))

    def test_gate(self):
        self.assertFalse(qualified({"2022":{"path_fraction":.94,"feature_fraction":1}}))
        self.assertTrue(qualified({"2022":{"path_fraction":.95,"feature_fraction":.95}}))

    def test_small_sample(self):
        self.assertIsNone(inference([{"day":"2022-01-03","x":1.}],"x")["p_approx"])

if __name__=="__main__":
    unittest.main()
