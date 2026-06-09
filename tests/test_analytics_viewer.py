"""
Integration tests for analytics_viewer.py (Offline Viewer)

Tests cover:
- GET /              → 200 and HTML
- GET /api/files     → list of discovered files (mocked glob)
- GET /api/analyze   → correct analytics result for a real temp CSV
- GET /api/analyze   → 400 for missing path param
- GET /api/analyze   → 404 for nonexistent file
- GET /api/analyze   → 404 for path traversal / non-.csv extension
- POST /api/analyze  → batch analysis (local mode)
- Remote mode        → viewer proxies /api/files and /api/analyze to remote data_api
"""
import os
import sys
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import analytics_viewer as av
from tests.fixtures import make_csv_file, EXPECTED


class TestAnalyticsViewerPages(unittest.TestCase):
    def setUp(self):
        av.app.config['TESTING'] = True
        self.client = av.app.test_client()

    def test_index_returns_200(self):
        resp = self.client.get('/')
        self.assertEqual(resp.status_code, 200)

    def test_index_returns_html(self):
        resp = self.client.get('/')
        self.assertIn(b'html', resp.data.lower())


class TestAnalyticsViewerFilesAPI(unittest.TestCase):
    def setUp(self):
        av.app.config['TESTING'] = True
        self.client = av.app.test_client()

    def test_files_nonexistent_root_returns_200_with_error(self):
        resp = self.client.get('/api/files?root=/nonexistent/path/xyz')
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn('error', data)

    def test_files_returns_list_key(self):
        resp = self.client.get('/api/files?root=/nonexistent/path/xyz')
        data = resp.get_json()
        self.assertIn('files', data)

    def test_files_with_real_dir_returns_files(self):
        """Scan a real temp directory containing a CSV."""
        import tempfile, shutil
        tmpdir = tempfile.mkdtemp()
        csv_path = os.path.join(tmpdir, "ProdLog_260515.csv")
        # write a tiny utf-16 csv
        with open(csv_path, 'w', encoding='utf-16') as f:
            f.write("26/05/15 08:00:00,E0,Production counter Up,,\n")
        try:
            resp = self.client.get(f'/api/files?root={tmpdir}')
            data = resp.get_json()
            self.assertIsInstance(data['files'], dict)
            # Verify the file is buried in the 'Other'/'General'/'Unknown' fallback branches
            file_entry = data['files']['Other']['General']['Unknown'][0]
            self.assertEqual(file_entry['filename'], 'ProdLog_260515.csv')
        finally:
            shutil.rmtree(tmpdir)


class TestAnalyticsViewerAnalyzeAPI(unittest.TestCase):
    def setUp(self):
        av.app.config['TESTING'] = True
        self.client = av.app.test_client()
        self.csv_path = make_csv_file()

    def tearDown(self):
        os.unlink(self.csv_path)

    def test_analyze_no_path_returns_400(self):
        resp = self.client.get('/api/analyze')
        self.assertEqual(resp.status_code, 400)

    def test_analyze_nonexistent_returns_404(self):
        resp = self.client.get('/api/analyze?path=/nonexistent/ProdLog.csv')
        self.assertEqual(resp.status_code, 404)

    def test_analyze_non_csv_extension_returns_404(self):
        resp = self.client.get('/api/analyze?path=/etc/passwd')
        self.assertEqual(resp.status_code, 404)

    def test_analyze_valid_file_returns_200(self):
        resp = self.client.get(f'/api/analyze?path={self.csv_path}')
        self.assertEqual(resp.status_code, 200)

    def test_analyze_returns_success_status(self):
        resp = self.client.get(f'/api/analyze?path={self.csv_path}')
        data = resp.get_json()
        self.assertEqual(data['status'], 'success')

    def test_analyze_returns_filename(self):
        resp = self.client.get(f'/api/analyze?path={self.csv_path}')
        data = resp.get_json()
        self.assertIn('filename', data)

    def test_analyze_correct_produced_kpi(self):
        resp = self.client.get(f'/api/analyze?path={self.csv_path}')
        data = resp.get_json()
        kpis = data['data']['kpis']
        self.assertEqual(kpis['total_produced'], EXPECTED['total_produced'])

    def test_analyze_correct_yield_rate(self):
        resp = self.client.get(f'/api/analyze?path={self.csv_path}')
        data = resp.get_json()
        kpis = data['data']['kpis']
        self.assertAlmostEqual(kpis['yield_rate'], EXPECTED['yield_rate'], places=1)

    def test_analyze_top_errors_present(self):
        resp = self.client.get(f'/api/analyze?path={self.csv_path}')
        data = resp.get_json()
        self.assertGreater(len(data['data']['top_errors']), 0)

    def test_analyze_timeline_present(self):
        resp = self.client.get(f'/api/analyze?path={self.csv_path}')
        data = resp.get_json()
        self.assertGreater(len(data['data']['timeline']), 0)


class TestAnalyticsViewerBatchLocal(unittest.TestCase):
    """POST /api/analyze batch mode -- local filesystem."""

    def setUp(self):
        av.app.config['TESTING'] = True
        self.client = av.app.test_client()
        self.csv_path = make_csv_file()

    def tearDown(self):
        os.unlink(self.csv_path)

    def test_batch_empty_paths_returns_400(self):
        resp = self.client.post('/api/analyze', json={'paths': []},
                                content_type='application/json')
        self.assertEqual(resp.status_code, 400)

    def test_batch_invalid_paths_returns_404(self):
        resp = self.client.post('/api/analyze',
                                json={'paths': ['/nonexistent/ProdLog.csv']},
                                content_type='application/json')
        self.assertEqual(resp.status_code, 404)

    def test_batch_valid_returns_200(self):
        resp = self.client.post('/api/analyze', json={'paths': [self.csv_path]},
                                content_type='application/json')
        self.assertEqual(resp.status_code, 200)

    def test_batch_valid_returns_success(self):
        resp = self.client.post('/api/analyze', json={'paths': [self.csv_path]},
                                content_type='application/json')
        self.assertEqual(resp.get_json()['status'], 'success')

    def test_batch_two_files_doubles_produced(self):
        resp = self.client.post('/api/analyze',
                                json={'paths': [self.csv_path, self.csv_path]},
                                content_type='application/json')
        kpis = resp.get_json()['data']['kpis']
        self.assertEqual(kpis['total_produced'], EXPECTED['total_produced'] * 2)


class TestAnalyticsViewerRemoteMode(unittest.TestCase):
    """
    Verifies that when _remote_base_url is set, /api/files and /api/analyze
    proxy to the remote data_api rather than reading local files.
    The remote HTTP call is mocked so no real network is needed.
    """

    REMOTE_URL = 'http://edge-pc-fake:5000'
    FAKE_FILES = {
        'Process1': {
            'ModelA': {
                '2605': [{'path': '/edge/ProdLog.csv', 'filename': 'ProdLog.csv', 'size_kb': 1.0}]
            }
        }
    }
    FAKE_ANALYSIS = {
        'status': 'success',
        'data': {
            'kpis': {'total_produced': 10, 'total_input': 10, 'total_scrap': 1, 'yield_rate': 90.0},
            'top_errors': [],
            'timeline': [],
        }
    }

    def setUp(self):
        av.app.config['TESTING'] = True
        self.client = av.app.test_client()
        # Activate remote mode
        self._remote_patch = patch.object(av, '_remote_base_url', self.REMOTE_URL)
        self._remote_patch.start()
        self._key_patch = patch.object(av, '_remote_api_key', None)
        self._key_patch.start()

    def tearDown(self):
        self._remote_patch.stop()
        self._key_patch.stop()

    def _mock_response(self, payload: dict, status_code: int = 200) -> MagicMock:
        mock_resp = MagicMock()
        mock_resp.status_code = status_code
        mock_resp.json.return_value = payload
        return mock_resp

    def test_files_remote_proxies_request(self):
        """GET /api/files should call the remote /api/files, not local glob."""
        mock_get = MagicMock(return_value=self._mock_response({'files': self.FAKE_FILES, 'root': '/edge'}))
        with patch('analytics_viewer.requests', create=True) as mock_requests:
            mock_requests.get = mock_get
            self.client.get('/api/files?root=/edge')
        mock_get.assert_called_once()
        call_url = mock_get.call_args[0][0]
        self.assertIn('edge-pc-fake', call_url)
        self.assertIn('/api/files', call_url)

    def test_files_remote_returns_remote_payload(self):
        """Response payload from remote is forwarded as-is."""
        mock_get = MagicMock(return_value=self._mock_response({'files': self.FAKE_FILES, 'root': '/edge'}))
        with patch('analytics_viewer.requests', create=True) as mock_requests:
            mock_requests.get = mock_get
            resp = self.client.get('/api/files?root=/edge')
        data = resp.get_json()
        self.assertEqual(data['files'], self.FAKE_FILES)

    def test_analyze_get_remote_proxies_request(self):
        """GET /api/analyze should call the remote /api/analyze."""
        mock_get = MagicMock(return_value=self._mock_response(self.FAKE_ANALYSIS))
        with patch('analytics_viewer.requests', create=True) as mock_requests:
            mock_requests.get = mock_get
            self.client.get('/api/analyze?path=/edge/ProdLog.csv')
        mock_get.assert_called_once()
        call_url = mock_get.call_args[0][0]
        self.assertIn('edge-pc-fake', call_url)
        self.assertIn('/api/analyze', call_url)

    def test_analyze_post_remote_proxies_request(self):
        """POST /api/analyze should call the remote /api/analyze via POST."""
        mock_post = MagicMock(return_value=self._mock_response(self.FAKE_ANALYSIS))
        with patch('analytics_viewer.requests', create=True) as mock_requests:
            mock_requests.post = mock_post
            self.client.post('/api/analyze',
                             json={'paths': ['/edge/ProdLog.csv']},
                             content_type='application/json')
        mock_post.assert_called_once()
        call_url = mock_post.call_args[0][0]
        self.assertIn('/api/analyze', call_url)

    def test_remote_unreachable_returns_502(self):
        """If remote is unreachable, viewer returns 502 rather than crashing."""
        with patch('analytics_viewer.requests', create=True) as mock_requests:
            mock_requests.get = MagicMock(side_effect=Exception('Connection refused'))
            resp = self.client.get('/api/analyze?path=/edge/ProdLog.csv')
        self.assertEqual(resp.status_code, 502)

    def test_remote_unauthorized_returns_401(self):
        """If remote returns 401, viewer propagates it cleanly."""
        mock_get = MagicMock(return_value=self._mock_response({'error': 'Unauthorized'}, status_code=401))
        with patch('analytics_viewer.requests', create=True) as mock_requests:
            mock_requests.get = mock_get
            resp = self.client.get('/api/analyze?path=/edge/ProdLog.csv')
        self.assertEqual(resp.status_code, 401)


if __name__ == '__main__':
    unittest.main(verbosity=2)
