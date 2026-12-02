import unittest

from sql_repro import run


class ReproductionTests(unittest.TestCase):
    def test_covering_index_and_rollback_preserve_aggregate(self):
        receipt = run()
        self.assertEqual(receipt["rows"], 120_000)
        matching_rows = range(42, 120_000, 997 * 3)
        expected = [len(matching_rows), sum(100 + row % 20_000 for row in matching_rows)]
        self.assertEqual(receipt["baseline"]["result"], expected)
        self.assertEqual(receipt["indexed"]["result"], receipt["baseline"]["result"])
        self.assertEqual(receipt["rolled_back"]["plan"], receipt["baseline"]["plan"])
        self.assertIn("USING COVERING INDEX", receipt["indexed"]["plan"][0])
