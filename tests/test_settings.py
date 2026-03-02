import unittest
import os
import sys
import yaml

# Fix for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.core import settings

class TestSettings(unittest.TestCase):
    def test_agents_loading(self):
        # Verify that AGENTS is a list (even if empty)
        self.assertIsInstance(settings.AGENTS, list)
        
        # If there are agents, verify the structure of the first one
        if settings.AGENTS:
            agent = settings.AGENTS[0]
            self.assertIn('id', agent)
            self.assertIn('name', agent)
            self.assertIn('url', agent)

if __name__ == '__main__':
    unittest.main()
