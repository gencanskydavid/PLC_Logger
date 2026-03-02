import os
import pandas as pd
from modules.analytics import AnalyticsEngine
from modules.core import settings

def run_1week_test():
    print("=== PLC MONITORING: 1-WEEK INTENSITY TEST ===")
    
    # Initialize engine
    engine = AnalyticsEngine()
    
    print("\n[STEP 1] Scanning for files in the last 168 hours (1 Week)...")
    files = engine.get_log_files(hours=168)
    print(f"Total log files detected: {len(files)}")
    
    if not files:
        print("!!! WARNING: No files found in the last 7 days. Scanning entire history instead...")
        files = engine.get_log_files(hours=24 * 365)
        print(f"Total historical log files detected: {len(files)}")

    if not files:
        print("FAILED: No data found to analyze.")
        return

    print("\n[STEP 2] Running 1-Week Analytics Engine...")
    # Use a very large window if no recent files, or 168 if there are
    window = 168 if len(engine.get_log_files(hours=168)) > 0 else 24*365
    data = engine.process_recent_data(window_hours=window, compare_historical=True)
    
    if data:
        print("\n--- ANALYTICS RESULTS: 1-WEEK OVERVIEW ---")
        print(f"Machine: {data['machine_name']}")
        print(f"Generated at: {data['timestamp']}")
        
        print("\n[E03 ERROR FREQUENCY]")
        if not data['e03_summary'].empty:
            print(data['e03_summary'].to_string(index=False))
        else:
            print("No E03 errors found in this period.")
            
        print("\n[PRODUCTION VOLUME (E0/E1)]")
        if not data['prod_stats'].empty:
            print(data['prod_stats'].to_string())
        else:
            print("No production events found in this period.")
            
        if 'baseline' in data and data['baseline'] is not None:
            print("\n[HISTORICAL BASELINE (30-DAY AVG)]")
            print(data['baseline'].to_string())
            
        # Outlier Check
        print("\n[OUTLIER DETECTION]")
        outliers = engine.detect_outliers(data['e03_summary'], threshold=5) # Lower threshold for test
        if not outliers.empty:
            print("ALERT: High-frequency errors detected!")
            print(outliers.to_string(index=False))
        else:
            print("Success: No systemic outliers detected (Threshold=5).")
            
    else:
        print("FAILED: Data processing returned None.")

if __name__ == "__main__":
    run_1week_test()
