"""
Integration tests for data_api.py (Edge Sidecar)
Uses Flask test client — no live server or real files needed.

Tests cover:
- /api/status when no log files exist → warning response
- /api/status with mocked log files → success with correct merged KPIs
- merge_kpi_data() logic across multiple process files
"""
import os
import sys
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import the flask app from data_api
import data_api as api_module
from tests.fixtures import make_csv_file, EXPECTED


class TestDataApiStatusNoFiles(unittest.TestCase):
    def setUp(self):
        api_module.app.config['TESTING'] = True
        self.client = api_module.app.test_client()

    def test_status_no_files_returns_200(self):
        with patch.object(api_module, 'find_todays_logs', return_value=[]):
            resp = self.client.get('/api/status')
            self.assertEqual(resp.status_code, 200)

    def test_status_no_files_returns_warning(self):
        with patch.object(api_module, 'find_todays_logs', return_value=[]):
            resp = self.client.get('/api/status')
            data = resp.get_json()
            self.assertEqual(data['status'], 'warning')

    def test_status_no_files_has_empty_data(self):
        with patch.object(api_module, 'find_todays_logs', return_value=[]):
            resp = self.client.get('/api/status')
            data = resp.get_json()
            kpis = data['data']['kpis']
            self.assertEqual(kpis['total_produced'], 0)
            self.assertEqual(kpis['yield_rate'], 0.0)


class TestDataApiStatusWithFiles(unittest.TestCase):
    def setUp(self):
        api_module.app.config['TESTING'] = True
        self.client = api_module.app.test_client()
        self.csv_path = make_csv_file()

    def tearDown(self):
        os.unlink(self.csv_path)

    def test_status_with_file_returns_success(self):
        with patch.object(api_module, 'find_todays_logs', return_value=[self.csv_path]):
            resp = self.client.get('/api/status')
            data = resp.get_json()
            self.assertEqual(data['status'], 'success')

    def test_status_with_file_reports_active_files(self):
        with patch.object(api_module, 'find_todays_logs', return_value=[self.csv_path]):
            resp = self.client.get('/api/status')
            data = resp.get_json()
            self.assertEqual(data['active_files'], 1)

    def test_status_correct_produced_kpi(self):
        with patch.object(api_module, 'find_todays_logs', return_value=[self.csv_path]):
            resp = self.client.get('/api/status')
            kpis = resp.get_json()['data']['kpis']
            self.assertEqual(kpis['total_produced'], EXPECTED['total_produced'])

    def test_status_correct_yield_rate(self):
        with patch.object(api_module, 'find_todays_logs', return_value=[self.csv_path]):
            resp = self.client.get('/api/status')
            kpis = resp.get_json()['data']['kpis']
            self.assertAlmostEqual(kpis['yield_rate'], EXPECTED['yield_rate'], places=1)

    def test_status_top_errors_present(self):
        with patch.object(api_module, 'find_todays_logs', return_value=[self.csv_path]):
            resp = self.client.get('/api/status')
            errors = resp.get_json()['data']['top_errors']
            self.assertGreater(len(errors), 0)

    def test_status_timeline_present(self):
        with patch.object(api_module, 'find_todays_logs', return_value=[self.csv_path]):
            resp = self.client.get('/api/status')
            timeline = resp.get_json()['data']['timeline']
            self.assertGreater(len(timeline), 0)


class TestMergeKpiData(unittest.TestCase):
    """Unit tests for the merge_kpi_data() aggregation function."""

    def test_merge_sums_kpis_across_two_results(self):
        result_a = {
            "status": "success",
            "data": {
                "kpis": {"total_produced": 10, "total_input": 10, "total_scrap": 1, "yield_rate": 90.0},
                "top_errors": [{"description": "Error A", "count": 5}],
                "timeline": [{"hour": "08:00", "produced": 10, "scrap": 1, "errors": 1}],
            }
        }
        result_b = {
            "status": "success",
            "data": {
                "kpis": {"total_produced": 5, "total_input": 5, "total_scrap": 0, "yield_rate": 100.0},
                "top_errors": [{"description": "Error A", "count": 3}],
                "timeline": [{"hour": "08:00", "produced": 5, "scrap": 0, "errors": 0}],
            }
        }
        merged = api_module.engine.merge_results([result_a, result_b])
        self.assertEqual(merged["kpis"]["total_produced"], 15)
        self.assertEqual(merged["kpis"]["total_input"], 15)
        self.assertEqual(merged["kpis"]["total_scrap"], 1)

    def test_merge_recalculates_yield_rate(self):
        result_a = {
            "status": "success",
            "data": {
                "kpis": {"total_produced": 10, "total_input": 10, "total_scrap": 2, "yield_rate": 80.0},
                "top_errors": [], "timeline": [],
            }
        }
        merged = api_module.engine.merge_results([result_a])
        # 8/10 * 100 = 80
        self.assertAlmostEqual(merged["kpis"]["yield_rate"], 80.0, places=1)

    def test_merge_combines_same_hour_timeline(self):
        result_a = {
            "status": "success",
            "data": {
                "kpis": {"total_produced": 5, "total_input": 5, "total_scrap": 0, "yield_rate": 100.0},
                "top_errors": [],
                "timeline": [{"hour": "08:00", "produced": 5, "scrap": 0, "errors": 0}],
            }
        }
        result_b = {
            "status": "success",
            "data": {
                "kpis": {"total_produced": 3, "total_input": 3, "total_scrap": 0, "yield_rate": 100.0},
                "top_errors": [],
                "timeline": [{"hour": "08:00", "produced": 3, "scrap": 0, "errors": 0}],
            }
        }
        merged = api_module.engine.merge_results([result_a, result_b])
        self.assertEqual(len(merged["timeline"]), 1)
        self.assertEqual(merged["timeline"][0]["produced"], 8)

    def test_merge_skips_error_results(self):
        bad = {"status": "error", "message": "Could not read file"}
        good = {
            "status": "success",
            "data": {
                "kpis": {"total_produced": 5, "total_input": 5, "total_scrap": 0, "yield_rate": 100.0},
                "top_errors": [], "timeline": [],
            }
        }
        merged = api_module.engine.merge_results([bad, good])
        self.assertEqual(merged["kpis"]["total_produced"], 5)

    def test_merge_caps_top_errors_at_5(self):
        top_errors = [{"description": f"Error {i}", "count": 10 - i} for i in range(8)]
        result = {
            "status": "success",
            "data": {
                "kpis": {"total_produced": 0, "total_input": 0, "total_scrap": 0, "yield_rate": 0.0},
                "top_errors": top_errors,
                "timeline": [],
            }
        }
        merged = api_module.engine.merge_results([result])
        self.assertLessEqual(len(merged["top_errors"]), 5)


if __name__ == '__main__':
    unittest.main(verbosity=2)
