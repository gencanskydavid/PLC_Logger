"""
Integration tests for global_dashboard.py (Central Hub)
Uses Flask test client with mocked requests to machine sidecars.

Tests cover:
- GET /              → 200 and HTML response
- GET /machine/<id>  → 200 and HTML response
- GET /api/machines  → JSON list with correct fields
- GET /api/machine/<id> → JSON with full analytics payload
- Offline machine    → correctly marked as 'offline'
"""
import os
import sys
import json
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import global_dashboard as gd
from tests.fixtures import EXPECTED


# ── Fake API response that mirrors what data_api.py would return ──────────────

FAKE_API_RESPONSE = {
    "status": "success",
    "active_files": 1,
    "data": {
        "kpis": {
            "total_produced": EXPECTED["total_produced"],
            "total_input":    EXPECTED["total_input"],
            "total_scrap":    EXPECTED["total_scrap"],
            "yield_rate":     EXPECTED["yield_rate"],
        },
        "top_errors": [
            {"description": EXPECTED["top_error_1_desc"], "count": EXPECTED["top_error_1_count"]},
            {"description": EXPECTED["top_error_2_desc"], "count": EXPECTED["top_error_2_count"]},
        ],
        "timeline": [
            {"hour": "08:00", "produced": EXPECTED["hour_08_produced"], "scrap": 1, "errors": EXPECTED["hour_08_errors"]},
            {"hour": "09:00", "produced": EXPECTED["hour_09_produced"], "scrap": 0, "errors": EXPECTED["hour_09_errors"]},
        ]
    }
}


def _inject_fake_machine():
    """Helper: populate _store with a fake online machine entry."""
    with gd._lock:
        gd._store["unit1"] = {
            "name":      "Unit 1 - Glue",
            "url":       "http://127.0.0.1:5000/api/status",
            "status":    "success",
            "data":      FAKE_API_RESPONSE["data"],
            "last_seen": "08:00:00",
        }


def _inject_offline_machine():
    """Helper: populate _store with a fake offline machine entry."""
    with gd._lock:
        gd._store["unit2"] = {
            "name":      "Unit 2 - Reflector",
            "url":       "http://192.168.1.102:5000/api/status",
            "status":    "offline",
            "data":      {},
            "last_seen": "—",
        }


class TestGlobalDashboardPages(unittest.TestCase):
    def setUp(self):
        gd.app.config['TESTING'] = True
        self.client = gd.app.test_client()
        with gd._lock:
            gd._store.clear()
        _inject_fake_machine()

    def test_index_returns_200(self):
        resp = self.client.get('/')
        self.assertEqual(resp.status_code, 200)

    def test_index_returns_html(self):
        resp = self.client.get('/')
        self.assertIn(b'html', resp.data.lower())

    def test_machine_detail_page_returns_200(self):
        resp = self.client.get('/machine/unit1')
        self.assertEqual(resp.status_code, 200)

    def test_machine_detail_page_unknown_returns_404(self):
        resp = self.client.get('/machine/nonexistent_xyz')
        self.assertEqual(resp.status_code, 404)


class TestGlobalDashboardAPIMachines(unittest.TestCase):
    def setUp(self):
        gd.app.config['TESTING'] = True
        self.client = gd.app.test_client()
        with gd._lock:
            gd._store.clear()
        _inject_fake_machine()
        _inject_offline_machine()

    def test_api_machines_returns_200(self):
        resp = self.client.get('/api/machines')
        self.assertEqual(resp.status_code, 200)

    def test_api_machines_returns_list(self):
        data = self.client.get('/api/machines').get_json()
        self.assertIsInstance(data, list)

    def test_api_machines_count(self):
        data = self.client.get('/api/machines').get_json()
        self.assertEqual(len(data), 2)

    def test_api_machines_contains_required_fields(self):
        data = self.client.get('/api/machines').get_json()
        for machine in data:
            for field in ['id', 'name', 'status', 'last_seen', 'total_produced', 'yield_rate']:
                self.assertIn(field, machine, f"Field '{field}' missing from machine card")

    def test_api_machines_online_kpis(self):
        data = self.client.get('/api/machines').get_json()
        unit1 = next(m for m in data if m['id'] == 'unit1')
        self.assertEqual(unit1['total_produced'], EXPECTED['total_produced'])
        self.assertAlmostEqual(unit1['yield_rate'], EXPECTED['yield_rate'], places=1)

    def test_api_machines_offline_has_zero_kpis(self):
        data = self.client.get('/api/machines').get_json()
        unit2 = next(m for m in data if m['id'] == 'unit2')
        self.assertEqual(unit2['status'], 'offline')
        self.assertEqual(unit2['total_produced'], 0)


class TestGlobalDashboardAPIMachineDetail(unittest.TestCase):
    def setUp(self):
        gd.app.config['TESTING'] = True
        self.client = gd.app.test_client()
        with gd._lock:
            gd._store.clear()
        _inject_fake_machine()

    def test_api_machine_detail_returns_200(self):
        resp = self.client.get('/api/machine/unit1')
        self.assertEqual(resp.status_code, 200)

    def test_api_machine_detail_404_for_unknown(self):
        resp = self.client.get('/api/machine/unknown_xyz')
        self.assertEqual(resp.status_code, 404)

    def test_api_machine_detail_has_kpis(self):
        data = self.client.get('/api/machine/unit1').get_json()
        self.assertIn('kpis', data)

    def test_api_machine_detail_has_timeline(self):
        data = self.client.get('/api/machine/unit1').get_json()
        self.assertIn('timeline', data)
        self.assertGreater(len(data['timeline']), 0)

    def test_api_machine_detail_has_top_errors(self):
        data = self.client.get('/api/machine/unit1').get_json()
        self.assertIn('top_errors', data)
        self.assertGreater(len(data['top_errors']), 0)

    def test_api_machine_detail_correct_produced(self):
        data = self.client.get('/api/machine/unit1').get_json()
        self.assertEqual(data['kpis']['total_produced'], EXPECTED['total_produced'])

    def test_api_machine_detail_correct_name(self):
        data = self.client.get('/api/machine/unit1').get_json()
        self.assertEqual(data['name'], 'Unit 1 - Glue')


if __name__ == '__main__':
    unittest.main(verbosity=2)
