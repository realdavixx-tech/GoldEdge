import unittest

from goldedge.retail_gold_qa import summarize


class GoldOpportunityTests(unittest.TestCase):
    def test_requires_both_sides_and_every_year(self):
        balanced = [(f"{year}-01-01", "signal", side, 1)
                    for year in range(2015, 2022) for side in (-1, 1)
                    for _ in range(15)]
        self.assertTrue(summarize(balanced)["count_gate_passed"])
        self.assertFalse(summarize(balanced[30:] + balanced[30:60])["count_gate_passed"])
        one_sided = [(day, reason, 1, ticks) for day, reason, _, ticks in balanced]
        self.assertFalse(summarize(one_sided)["count_gate_passed"])
        self.assertFalse(summarize(balanced[:199])["count_gate_passed"])
