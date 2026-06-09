"""
Additional integration tests for data_api.py — Option A historical endpoints.

New tests cover:
- GET /api/files     → list of discovered files (valid and invalid root)
- GET /api/analyze   → single file analysis
- POST /api/analyze  → batch file analysis
- API key enforcement when DATA_API_KEY is configured
"""
import os
import sys
import json
import shutil
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import data_api as api_module
from tests.fixtures import make_csv_file, EXPECTED


# ── /api/files ────────────────────────────────────────────────────────────────────

class TestDataApiFilesEndpoint(unittest.TestCase):
    def setUp(self):
        api_module.app.config['TESTING'] = True
        self.client = api_module.app.test_client()
        # Patch _API_KEY to None so auth is disabled for most tests
        self.key_patch = patch.object(api_module, '_API_KEY', None)
        self.key_patch.start()

    def tearDown(self):
        self.key_patch.stop()

    def test_files_nonexistent_root_returns_200_with_error(self):
        resp = self.client.get('/api/files?root=/nonexistent/xyz')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('error', resp.get_json())

    def test_files_returns_files_key(self):
        resp = self.client.get('/api/files?root=/nonexistent/xyz')
        self.assertIn('files', resp.get_json())

    def test_files_valid_dir_returns_dict(self):
        tmpdir = tempfile.mkdtemp()
        csv_path = os.path.join(tmpdir, 'ProdLog_260518.csv')
        with open(csv_path, 'w', encoding='utf-16') as f:
            f.write("26/05/18 08:00:00,E0,Production counter Up,,\n")
        try:
            resp = self.client.get(f'/api/files?root={tmpdir}')
            data = resp.get_json()
            self.assertIsInstance(data['files'], dict)
            # Falls through to the Other/General/Unknown branch (no Process/Model folder)
            self.assertIn('Other', data['files'])
        finally:
            shutil.rmtree(tmpdir)

    def test_files_returns_root_key(self):
        tmpdir = tempfile.mkdtemp()
        try:
            resp = self.client.get(f'/api/files?root={tmpdir}')
            data = resp.get_json()
            # Returns 'root' key even for an empty dir
            self.assertIn('root', data)
        finally:
            shutil.rmtree(tmpdir)


# ── /api/analyze (GET single file) ───────────────────────────────────────────────

class TestDataApiAnalyzeSingleEndpoint(unittest.TestCase):
    def setUp(self):
        api_module.app.config['TESTING'] = True
        self.client = api_module.app.test_client()
        self.key_patch = patch.object(api_module, '_API_KEY', None)
        self.key_patch.start()
        self.csv_path = make_csv_file()

    def tearDown(self):
        self.key_patch.stop()
        os.unlink(self.csv_path)

    def test_analyze_get_no_path_returns_400(self):
        resp = self.client.get('/api/analyze')
        self.assertEqual(resp.status_code, 400)

    def test_analyze_get_nonexistent_returns_404(self):
        resp = self.client.get('/api/analyze?path=/nonexistent/ProdLog.csv')
        self.assertEqual(resp.status_code, 404)

    def test_analyze_get_non_csv_returns_404(self):
        resp = self.client.get('/api/analyze?path=/etc/passwd')
        self.assertEqual(resp.status_code, 404)

    def test_analyze_get_valid_returns_200(self):
        resp = self.client.get(f'/api/analyze?path={self.csv_path}')
        self.assertEqual(resp.status_code, 200)

    def test_analyze_get_valid_returns_success_status(self):
        resp = self.client.get(f'/api/analyze?path={self.csv_path}')
        self.assertEqual(resp.get_json()['status'], 'success')

    def test_analyze_get_correct_produced_kpi(self):
        resp = self.client.get(f'/api/analyze?path={self.csv_path}')
        kpis = resp.get_json()['data']['kpis']
        self.assertEqual(kpis['total_produced'], EXPECTED['total_produced'])

    def test_analyze_get_returns_filename(self):
        resp = self.client.get(f'/api/analyze?path={self.csv_path}')
        self.assertIn('filename', resp.get_json())

    def test_analyze_get_correct_yield_rate(self):
        resp = self.client.get(f'/api/analyze?path={self.csv_path}')
        kpis = resp.get_json()['data']['kpis']
        self.assertAlmostEqual(kpis['yield_rate'], EXPECTED['yield_rate'], places=1)


# ── /api/analyze (POST batch) ────────────────────────────────────────────────────

class TestDataApiAnalyzeBatchEndpoint(unittest.TestCase):
    def setUp(self):
        api_module.app.config['TESTING'] = True
        self.client = api_module.app.test_client()
        self.key_patch = patch.object(api_module, '_API_KEY', None)
        self.key_patch.start()
        self.csv_path = make_csv_file()

    def tearDown(self):
        self.key_patch.stop()
        os.unlink(self.csv_path)

    def test_analyze_post_empty_paths_returns_400(self):
        resp = self.client.post('/api/analyze', json={'paths': []},
                                content_type='application/json')
        self.assertEqual(resp.status_code, 400)

    def test_analyze_post_invalid_paths_returns_404(self):
        resp = self.client.post('/api/analyze',
                                json={'paths': ['/nonexistent/ProdLog.csv']},
                                content_type='application/json')
        self.assertEqual(resp.status_code, 404)

    def test_analyze_post_valid_returns_200(self):
        resp = self.client.post('/api/analyze', json={'paths': [self.csv_path]},
                                content_type='application/json')
        self.assertEqual(resp.status_code, 200)

    def test_analyze_post_valid_returns_success(self):
        resp = self.client.post('/api/analyze', json={'paths': [self.csv_path]},
                                content_type='application/json')
        self.assertEqual(resp.get_json()['status'], 'success')

    def test_analyze_post_batch_sums_kpis(self):
        """Sending the same file twice should double the KPIs."""
        resp = self.client.post('/api/analyze',
                                json={'paths': [self.csv_path, self.csv_path]},
                                content_type='application/json')
        kpis = resp.get_json()['data']['kpis']
        self.assertEqual(kpis['total_produced'], EXPECTED['total_produced'] * 2)

    def test_analyze_post_returns_active_files(self):
        resp = self.client.post('/api/analyze', json={'paths': [self.csv_path]},
                                content_type='application/json')
        self.assertIn('active_files', resp.get_json())


# ── API key authentication ────────────────────────────────────────────────────────

class TestDataApiKeyAuth(unittest.TestCase):
    """Verifies that API key enforcement works when DATA_API_KEY is configured."""

    FAKE_KEY = 'test-secret-key-12345'

    def setUp(self):
        api_module.app.config['TESTING'] = True
        self.client = api_module.app.test_client()
        self.csv_path = make_csv_file()
        # Enable auth by patching the module-level key
        self.key_patch = patch.object(api_module, '_API_KEY', self.FAKE_KEY)
        self.key_patch.start()

    def tearDown(self):
        self.key_patch.stop()
        os.unlink(self.csv_path)

    def test_status_no_key_returns_401(self):
        with patch.object(api_module, 'find_todays_logs', return_value=[]):
            resp = self.client.get('/api/status')
            self.assertEqual(resp.status_code, 401)

    def test_status_wrong_key_returns_401(self):
        with patch.object(api_module, 'find_todays_logs', return_value=[]):
            resp = self.client.get('/api/status',
                                   headers={'X-API-Key': 'wrong-key'})
            self.assertEqual(resp.status_code, 401)

    def test_status_correct_key_returns_200(self):
        with patch.object(api_module, 'find_todays_logs', return_value=[]):
            resp = self.client.get('/api/status',
                                   headers={'X-API-Key': self.FAKE_KEY})
            self.assertEqual(resp.status_code, 200)

    def test_files_no_key_returns_401(self):
        resp = self.client.get('/api/files?root=/tmp')
        self.assertEqual(resp.status_code, 401)

    def test_files_correct_key_returns_200_or_error(self):
        resp = self.client.get('/api/files?root=/nonexistent',
                               headers={'X-API-Key': self.FAKE_KEY})
        # 200 with error payload — not 401
        self.assertEqual(resp.status_code, 200)
        self.assertNotEqual(resp.get_json().get('error'), 'Unauthorized')

    def test_analyze_get_no_key_returns_401(self):
        resp = self.client.get(f'/api/analyze?path={self.csv_path}')
        self.assertEqual(resp.status_code, 401)

    def test_analyze_get_correct_key_returns_200(self):
        resp = self.client.get(f'/api/analyze?path={self.csv_path}',
                               headers={'X-API-Key': self.FAKE_KEY})
        self.assertEqual(resp.status_code, 200)

    def test_analyze_post_no_key_returns_401(self):
        resp = self.client.post('/api/analyze', json={'paths': [self.csv_path]},
                                content_type='application/json')
        self.assertEqual(resp.status_code, 401)

    def test_analyze_post_correct_key_returns_200(self):
        resp = self.client.post('/api/analyze', json={'paths': [self.csv_path]},
                                content_type='application/json',
                                headers={'X-API-Key': self.FAKE_KEY})
        self.assertEqual(resp.status_code, 200)


if __name__ == '__main__':
    unittest.main(verbosity=2)
