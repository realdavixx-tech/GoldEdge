import unittest
from goldedge.profile_replay import run


class ProfileReplayTests(unittest.TestCase):
    def test_compressed_outputs_exact(self):
        result = run(2, 20, "diverse", 5)
        self.assertEqual(result["status"], "synthetic_exact_match")
        self.assertGreater(result["quotes"], 0)
        self.assertEqual(result["compressed_bytes"]["reference"],
                         result["compressed_bytes"]["experimental"])
        self.assertIn("function calls", result["profiles"]["experimental"])

    def test_invalid_profile_rows(self):
        with self.assertRaises(ValueError):
            run(1, 10, "repeated", 0)
