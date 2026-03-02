import unittest
import json
import os
import sys

# Fix for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from admin.dashboard_app import app, agent_data_store, lock
from modules.core import settings

class TestDashboardAPI(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True
        
        # Mock some data in the store
        with lock:
            agent_data_store['machine_1'] = {
                'name': 'PLC Station 1',
                'url': 'http://127.0.0.1:4197/status',
                'data': {
                    'status': 'ONLINE',
                    'timestamp': '2026-03-02 12:00:00',
                    'e03_count': 5,
                    'prod_volume': {
                        'E0': {'Proc1': 10},
                        'E1': {'Proc1': 8}
                    }
                }
            }

    def test_get_status(self):
        response = self.app.get('/api/status')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('machine_1', data)
        self.assertEqual(data['machine_1']['name'], 'PLC Station 1')

    def test_get_machine_detail(self):
        response = self.app.get('/api/machine/machine_1')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['machine_id'], 'machine_1')
        self.assertEqual(data['e03_count'], 5)
        # Verify flattened rows
        self.assertEqual(len(data['prod_rows']), 2)

    def test_get_machine_detail_not_found(self):
        response = self.app.get('/api/machine/non_existent')
        self.assertEqual(response.status_code, 404)

    def test_list_agents(self):
        response = self.app.get('/api/agents')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['id'], 'machine_1')

if __name__ == '__main__':
    unittest.main()
