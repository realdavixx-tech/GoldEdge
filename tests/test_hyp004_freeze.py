import io
import json
import tempfile
import unittest
from pathlib import Path
from goldedge.hyp004_runner import registered_plan,replay_archive,preserve,BreakoutRun
from goldedge.hyp004_core import SCENARIOS


class FreezeTests(unittest.TestCase):
    def test_registration(self):
        p={"id":"HYP-004","method":"fixed"}
        row={"plan":"HYP-004","spec":p,"attempt":None}
        registered_plan([row],p)
        for rows in ([],[{**row,"attempt":"old"}],[{**row,"spec":{"id":"HYP-004"}}]):
            with self.assertRaises(ValueError):
                registered_plan(rows,p)

    def test_calendar_guard(self):
        with self.assertRaises(ValueError):
            replay_archive(None,{}, {},io.StringIO(),days=[])

    def test_partial_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            runs={"base":BreakoutRun(SCENARIOS["base"])}
            preserve(root,runs,partial=True)
            self.assertEqual(json.loads((root/"base_partial_trades.json").read_text()),[])
            self.assertEqual(set(json.loads((root/"base_partial_daily.json").read_text())),
                             {"breakout","long","placebo","flat"})
