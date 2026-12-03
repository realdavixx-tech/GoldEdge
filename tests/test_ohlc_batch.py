import unittest
import numpy as np
from datetime import date

from goldedge.ohlc_archive import bars_for_window
from goldedge.ohlc_signals import load_trials
from goldedge.ohlc_simulator import simulate,size
from goldedge.ohlc_screen import BLOCKED,candidate


def fixtures():
    bars=[]
    for i in range(5):
        bars.append(dict(day="2019-01-02",open_ms=i*900000,
                         close_ms=(i+1)*900000,session_bar=i+1,
                         session_last=i==4,O=2000.,H=2001.,L=1999.,C=2000.))
    signals=[dict(entry_side=0,stop_distance=10.,exit_long=False,exit_short=False)
             for _ in bars]
    signals[0]["entry_side"]=1
    return bars,signals


class OHLCBatchTests(unittest.TestCase):
    def test_bar_grid_half_open_and_missing(self):
        stamps=np.arange(0,600000,1000,dtype=np.int64)
        mid=100.+stamps/100000.
        rows=bars_for_window(date(2019,1,2),0,900000,5,stamps,mid)
        self.assertEqual(len(rows),3)
        self.assertEqual(rows[0]["O"],100.)
        self.assertEqual(rows[1]["O"],103.)
        self.assertIsNone(rows[2]["O"])
        self.assertTrue(rows[2]["session_last"])
        self.assertEqual(rows[0]["ticks"],300)

    def test_internal_gap_not_forward_filled(self):
        stamps=np.array([0,1000,299999])
        rows=bars_for_window(date(2019,1,2),0,300000,5,stamps,np.ones(3))
        self.assertEqual(rows[0]["coverage"],"internal_gap")
        self.assertIsNone(rows[0]["C"])

    def test_ambiguous_stop_first_and_risk(self):
        spec=load_trials()["OHLC30-07"]
        bars,signals=fixtures()
        bars[1].update(H=2030.,L=1980.)
        summary,trades,_=simulate(spec,bars,"base",signals)
        self.assertEqual(summary["trades"],1)
        self.assertEqual(summary["counts"]["ambiguous_stop_first"],1)
        self.assertEqual(trades[0]["entry_bar"],1)
        self.assertEqual(trades[0]["reason"],"stop")
        self.assertLess(trades[0]["net_usd"],0)
        self.assertEqual(size(spec,1.)[1],"cost_veto")

    def test_missing_entry_expires(self):
        spec=load_trials()["OHLC30-07"]
        bars,signals=fixtures()
        bars[1].update(O=None,H=None,L=None,C=None)
        summary,trades,_=simulate(spec,bars,"stress",signals)
        self.assertEqual(trades,[])
        self.assertEqual(summary["counts"]["expired_entry"],1)

    def test_missing_exit_remains_unresolved(self):
        spec=load_trials()["OHLC30-07"]
        bars,signals=fixtures()
        bars[-1].update(O=None,H=None,L=None,C=None)
        summary,trades,_=simulate(spec,bars,"base",signals)
        self.assertEqual(trades,[])
        self.assertEqual(summary["counts"]["unresolved_trades"],1)

    def test_all_rows_accounted_for(self):
        trials=load_trials()
        self.assertEqual(len(trials),30)
        self.assertEqual(len(BLOCKED),5)
        self.assertTrue(all(k in trials for k in BLOCKED))
        self.assertFalse(candidate({"status":"coverage_blocked"}))


if __name__=="__main__":
    unittest.main()
