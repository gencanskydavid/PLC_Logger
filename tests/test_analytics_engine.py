"""
Unit tests for modules/analytics_engine.py

Tests cover:
- Missing file → error response
- Empty file → empty result
- Normal file → correct KPIs, error pareto, hourly timeline
- All-scrap scenario → yield clamped to 0%
- No errors → empty top_errors list
- Malformed lines → gracefully skipped
"""
import os
import sys
import unittest

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.analytics_engine import AnalyticsEngine
from tests.fixtures import make_csv_file, make_empty_csv_file, EXPECTED


class TestAnalyticsEngineMissingFile(unittest.TestCase):
    def setUp(self):
        self.engine = AnalyticsEngine()

    def test_missing_file_returns_error_status(self):
        result = self.engine.analyze_file("/nonexistent/path/ProdLog.csv")
        self.assertEqual(result["status"], "error")
        self.assertIn("message", result)

    def test_missing_file_message_mentions_not_found(self):
        result = self.engine.analyze_file("/nonexistent/ProdLog.csv")
        self.assertIn("not found", result["message"].lower())


class TestAnalyticsEngineEmptyFile(unittest.TestCase):
    def setUp(self):
        self.engine = AnalyticsEngine()
        self.path = make_empty_csv_file()

    def tearDown(self):
        os.unlink(self.path)

    def test_empty_file_returns_success(self):
        result = self.engine.analyze_file(self.path)
        self.assertEqual(result["status"], "success")

    def test_empty_file_has_zero_kpis(self):
        result = self.engine.analyze_file(self.path)
        data = result.get("data", {})
        kpis = data.get("kpis", {})
        self.assertEqual(kpis.get("total_produced", -1), 0)
        self.assertEqual(kpis.get("total_input", -1), 0)
        self.assertEqual(kpis.get("total_scrap", -1), 0)
        self.assertEqual(kpis.get("yield_rate", -1), 0.0)

    def test_empty_file_has_empty_lists(self):
        result = self.engine.analyze_file(self.path)
        data = result.get("data", {})
        self.assertEqual(data.get("top_errors"), [])
        self.assertEqual(data.get("timeline"), [])


class TestAnalyticsEngineNormalFile(unittest.TestCase):
    def setUp(self):
        self.engine = AnalyticsEngine()
        self.path = make_csv_file()

    def tearDown(self):
        os.unlink(self.path)

    # ── KPIs ──────────────────────────────────────────────────────────────────

    def test_kpi_total_produced(self):
        data = self.engine.analyze_file(self.path)["data"]
        self.assertEqual(data["kpis"]["total_produced"], EXPECTED["total_produced"])

    def test_kpi_total_input(self):
        data = self.engine.analyze_file(self.path)["data"]
        self.assertEqual(data["kpis"]["total_input"], EXPECTED["total_input"])

    def test_kpi_total_scrap(self):
        data = self.engine.analyze_file(self.path)["data"]
        self.assertEqual(data["kpis"]["total_scrap"], EXPECTED["total_scrap"])

    def test_kpi_yield_rate(self):
        data = self.engine.analyze_file(self.path)["data"]
        self.assertAlmostEqual(data["kpis"]["yield_rate"], EXPECTED["yield_rate"], places=1)

    # ── Error Pareto ──────────────────────────────────────────────────────────

    def test_top_errors_count(self):
        data = self.engine.analyze_file(self.path)["data"]
        self.assertEqual(len(data["top_errors"]), 2)

    def test_top_error_1_description(self):
        data = self.engine.analyze_file(self.path)["data"]
        self.assertEqual(data["top_errors"][0]["description"], EXPECTED["top_error_1_desc"])

    def test_top_error_1_count(self):
        data = self.engine.analyze_file(self.path)["data"]
        self.assertEqual(data["top_errors"][0]["count"], EXPECTED["top_error_1_count"])

    def test_top_error_2_description(self):
        data = self.engine.analyze_file(self.path)["data"]
        self.assertEqual(data["top_errors"][1]["description"], EXPECTED["top_error_2_desc"])

    def test_errors_sorted_descending(self):
        data = self.engine.analyze_file(self.path)["data"]
        counts = [e["count"] for e in data["top_errors"]]
        self.assertEqual(counts, sorted(counts, reverse=True))

    # ── Timeline ──────────────────────────────────────────────────────────────

    def test_timeline_has_correct_hours(self):
        data = self.engine.analyze_file(self.path)["data"]
        hours = [t["hour"] for t in data["timeline"]]
        self.assertEqual(sorted(hours), sorted(EXPECTED["timeline_hours"]))

    def test_timeline_hour_08_produced(self):
        data = self.engine.analyze_file(self.path)["data"]
        h08 = next(t for t in data["timeline"] if t["hour"] == "08:00")
        self.assertEqual(h08["produced"], EXPECTED["hour_08_produced"])

    def test_timeline_hour_09_produced(self):
        data = self.engine.analyze_file(self.path)["data"]
        h09 = next(t for t in data["timeline"] if t["hour"] == "09:00")
        self.assertEqual(h09["produced"], EXPECTED["hour_09_produced"])

    def test_timeline_hour_08_errors(self):
        data = self.engine.analyze_file(self.path)["data"]
        h08 = next(t for t in data["timeline"] if t["hour"] == "08:00")
        self.assertEqual(h08["errors"], EXPECTED["hour_08_errors"])

    def test_timeline_hour_09_errors(self):
        data = self.engine.analyze_file(self.path)["data"]
        h09 = next(t for t in data["timeline"] if t["hour"] == "09:00")
        self.assertEqual(h09["errors"], EXPECTED["hour_09_errors"])

    def test_timeline_hour_08_scrap(self):
        data = self.engine.analyze_file(self.path)["data"]
        h08 = next(t for t in data["timeline"] if t["hour"] == "08:00")
        self.assertEqual(h08["scrap"], 1)

    def test_timeline_hour_09_scrap(self):
        data = self.engine.analyze_file(self.path)["data"]
        h09 = next(t for t in data["timeline"] if t["hour"] == "09:00")
        self.assertEqual(h09["scrap"], 0)


class TestAnalyticsEngineEdgeCases(unittest.TestCase):
    def setUp(self):
        self.engine = AnalyticsEngine()

    def test_yield_clamped_to_zero_when_all_scrap(self):
        """More scrap than produced should never yield a negative rate."""
        rows = [
            "26/05/15 08:00:00,E0,Production counter Up,,",
            "26/05/15 08:01:00,E2,NG counter Up,,",
            "26/05/15 08:02:00,E2,NG counter Up,,",
            "26/05/15 08:03:00,E2,NG counter Up,,",
        ]
        path = make_csv_file(rows=rows)
        try:
            data = self.engine.analyze_file(path)["data"]
            self.assertGreaterEqual(data["kpis"]["yield_rate"], 0.0)
        finally:
            os.unlink(path)

    def test_no_errors_returns_empty_top_errors(self):
        rows = [
            "26/05/15 08:00:00,E0,Production counter Up,,",
            "26/05/15 08:01:00,E1,Quantity counter Up,,",
        ]
        path = make_csv_file(rows=rows)
        try:
            data = self.engine.analyze_file(path)["data"]
            self.assertEqual(data["top_errors"], [])
        finally:
            os.unlink(path)

    def test_top_errors_capped_at_5(self):
        """Even with 10 distinct error types, only top 5 are returned."""
        rows = [f"26/05/15 08:{i:02d}:00,E03,Increment arbitrary counter,Error type {i},1"
                for i in range(10)]
        path = make_csv_file(rows=rows)
        try:
            data = self.engine.analyze_file(path)["data"]
            self.assertLessEqual(len(data["top_errors"]), 5)
        finally:
            os.unlink(path)

    def test_malformed_lines_do_not_raise(self):
        """Malformed lines should be silently skipped; file still parses."""
        rows = [
            "26/05/15 08:00:00,E0,Production counter Up,,",
            "THIS IS NOT A VALID CSV ROW AT ALL",
            "26/05/15 08:01:00,E0,Production counter Up,,",
        ]
        path = make_csv_file(rows=rows)
        try:
            result = self.engine.analyze_file(path)
            self.assertEqual(result["status"], "success")
        finally:
            os.unlink(path)

    def test_no_produced_yields_zero_rate(self):
        """Zero E0 events → yield_rate should be 0.0, not divide-by-zero."""
        rows = [
            "26/05/15 08:00:00,E1,Quantity counter Up,,",
            "26/05/15 08:01:00,E1,Quantity counter Up,,",
        ]
        path = make_csv_file(rows=rows)
        try:
            data = self.engine.analyze_file(path)["data"]
            self.assertEqual(data["kpis"]["yield_rate"], 0.0)
            self.assertEqual(data["kpis"]["total_produced"], 0)
        finally:
            os.unlink(path)


if __name__ == '__main__':
    unittest.main(verbosity=2)
