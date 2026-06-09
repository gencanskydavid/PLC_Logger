"""
PLC Logger Suite — Automated Test Runner & Health Check
This script runs the entire test suite, captures logs, and verifies the environment.
Usage: python run_suite.py
"""
import os
import sys
import unittest
import logging
import subprocess
from datetime import datetime

# Setup logging to file
LOG_FILE = "test_report.log"
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, mode='w'),
        logging.StreamHandler(sys.stdout)
    ]
)

def run_unittests():
    """Discovers and runs all tests in the tests/ directory."""
    logging.info("Step 1: Running Unit & Integration Tests...")
    loader = unittest.TestLoader()
    suite = loader.discover('tests', pattern='test_*.py')
    
    # Capture unittest output to both console and log file
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write("\n--- UNIT TEST OUTPUT ---\n")
        runner = unittest.TextTestRunner(verbosity=2, stream=f)
        result = runner.run(suite)
    
    return result.wasSuccessful()

def check_dependencies():
    """Verifies that all required libraries are installed."""
    logging.info("Step 2: Checking Dependencies...")
    required = ['pandas', 'flask', 'flask_cors', 'requests', 'yaml']
    missing = []
    for lib in required:
        try:
            __import__(lib.replace('-', '_'))
            logging.info(f"  [OK] {lib}")
        except ImportError:
            logging.error(f"  [MISSING] {lib}")
            missing.append(lib)
    
    if missing:
        logging.error(f"Please run: pip install {' '.join(missing)}")
        return False
    return True

def verify_paths():
    """Checks for required project folders."""
    logging.info("Step 3: Verifying Project Structure...")
    paths = [
        'modules/analytics_engine.py',
        'data_api.py',
        'global_dashboard.py',
        'analytics_viewer.py',
        'dashboard_templates/viewer_index.html',
        'tests/test_analytics_engine_batch.py'
    ]
    all_ok = True
    for p in paths:
        if os.path.exists(p):
            logging.info(f"  [OK] {p}")
        else:
            logging.error(f"  [MISSING] {p}")
            all_ok = False
    return all_ok

def main():
    print("==================================================")
    print("   PLC LOGGER SUITE — HEALTH CHECK & TESTS        ")
    print("==================================================")
    print(f"Report will be saved to: {os.path.abspath(LOG_FILE)}")
    print()

    # 1. Dependency Check
    if not check_dependencies():
        logging.error("Dependency check failed. Fix missing libs first.")
        sys.exit(1)

    # 2. Path Check
    if not verify_paths():
        logging.error("Project structure is incomplete.")
        sys.exit(1)

    # 3. Run Tests
    success = run_unittests()

    print("\n==================================================")
    if success:
        print("   ✅ ALL TESTS PASSED — SYSTEM READY           ")
        logging.info("Test suite completed successfully.")
    else:
        print("   ❌ TESTS FAILED — CHECK LOGS                  ")
        logging.error("Test suite failed. Review test_report.log for details.")
    print("==================================================")

    if not success:
        sys.exit(1)

if __name__ == "__main__":
    main()
