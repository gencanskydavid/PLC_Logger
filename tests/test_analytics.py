import unittest
import os
import shutil
import pandas as pd
from datetime import datetime
from modules.analytics import AnalyticsEngine

class TestAnalyticsEngine(unittest.TestCase):
    def setUp(self):
        # Create a temporary ShareData directory for testing
        self.test_dir = os.path.join(os.getcwd(), "TestShareData")
        os.makedirs(self.test_dir, exist_ok=True)
        self.engine = AnalyticsEngine(share_data_path=self.test_dir)

    def tearDown(self):
        # Clean up temporary directory
        shutil.rmtree(self.test_dir)

    def test_path_resolution(self):
        # Verify that the engine uses the provided path
        self.assertEqual(self.engine.share_data_path, self.test_dir)

    def test_get_log_files_empty(self):
        # Test with no files
        files = self.engine.get_log_files(hours=24)
        self.assertEqual(len(files), 0)

    def test_process_recent_data_structure(self):
        # This tests the structure even if data is missing (returns None)
        data = self.engine.process_recent_data(window_hours=8, compare_historical=False)
        self.assertIsNone(data)

if __name__ == '__main__':
    unittest.main()
