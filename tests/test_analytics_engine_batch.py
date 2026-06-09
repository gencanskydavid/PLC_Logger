"""
Tests for AnalyticsEngine batch processing.
Verifies that multiple files can be aggregated into a single KPI result.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.analytics_engine import AnalyticsEngine
from tests.fixtures import make_csv_file, EXPECTED

class TestAnalyticsEngineBatch(unittest.TestCase):
    def setUp(self):
        self.engine = AnalyticsEngine()
        # Create two identical test files
        self.path1 = make_csv_file()
        self.path2 = make_csv_file()

    def tearDown(self):
        if os.path.exists(self.path1): os.unlink(self.path1)
        if os.path.exists(self.path2): os.unlink(self.path2)

    def test_merge_sums_produced(self):
        result = self.engine.analyze_batch([self.path1, self.path2])
        # Expected is double the normal single file produced count
        self.assertEqual(result["data"]["kpis"]["total_produced"], EXPECTED["total_produced"] * 2)

    def test_merge_sums_scrap(self):
        result = self.engine.analyze_batch([self.path1, self.path2])
        self.assertEqual(result["data"]["kpis"]["total_scrap"], EXPECTED["total_scrap"] * 2)

    def test_merge_calculates_correct_yield(self):
        result = self.engine.analyze_batch([self.path1, self.path2])
        # Yield should stay the same as single file if files are identical
        self.assertAlmostEqual(result["data"]["kpis"]["yield_rate"], EXPECTED["yield_rate"], places=1)

    def test_merge_combines_timeline_hours(self):
        result = self.engine.analyze_batch([self.path1, self.path2])
        timeline = result["data"]["timeline"]
        # Hour 08 should have double the production
        h08 = next(t for t in timeline if t["hour"] == "08:00")
        self.assertEqual(h08["produced"], EXPECTED["hour_08_produced"] * 2)

    def test_merge_combines_error_counts(self):
        result = self.engine.analyze_batch([self.path1, self.path2])
        errors = result["data"]["top_errors"]
        # Error 1 should have double the count
        err1 = next(e for e in errors if e["description"] == EXPECTED["top_error_1_desc"])
        self.assertEqual(err1["count"], EXPECTED["top_error_1_count"] * 2)

    def test_analyze_batch_handles_empty_list(self):
        master = self.engine.merge_results([])
        self.assertEqual(master["kpis"]["total_produced"], 0)

if __name__ == '__main__':
    unittest.main()
