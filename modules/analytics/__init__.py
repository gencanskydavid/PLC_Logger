import pandas as pd
import os
import glob
from datetime import datetime, timedelta
from modules.core import settings

class AnalyticsEngine:
    def __init__(self, share_data_path=None):
        if share_data_path:
            self.share_data_path = share_data_path
        else:
            # Check local project folder first, then absolute fallback
            local_path = os.path.join(os.getcwd(), "ShareData")
            if os.path.exists(local_path):
                self.share_data_path = local_path
            else:
                self.share_data_path = "C:/ShareData"
        
        print(f"AnalyticsEngine utilizing data path: {self.share_data_path}")

    def get_log_files(self, hours=24):
        """Finds CSV log files modified within the last N hours."""
        files = []
        # Search for ProdLog_*.csv files in the share directory structure
        # Structure is ShareData/ProcessX/EasyProgram/Production inf/ModelY/ProdLog/YYMM/ProdLog_YYMMDD.csv
        search_pattern = os.path.join(self.share_data_path, "**", "ProdLog_*.csv")
        all_files = glob.glob(search_pattern, recursive=True)
        
        now = datetime.now()
        for f in all_files:
            if os.path.getmtime(f) > (now - timedelta(hours=hours)).timestamp():
                files.append(f)
        return files

    def analyze_e03_repeats(self, df):
        """Analyzes E03 error frequency and repeat patterns."""
        e03_df = df[df['event_code'] == 'E03'].copy()
        if e03_df.empty:
            return pd.DataFrame()
        
        # Group by error description to find repeats
        summary = e03_df.groupby(['process', 'error_desc']).size().reset_index(name='count')
        summary = summary.sort_values(by='count', ascending=False)
        return summary

    def get_production_stats(self, df):
        """Calculates production volume based on E0 and E1 events."""
        # E0 is Start production/Counter Up, E1 is Finish
        prod_df = df[df['event_code'].isin(['E0', 'E1', 'E03'])].copy()
        if prod_df.empty:
            return pd.DataFrame()
            
        stats = prod_df.groupby(['process', 'event_code']).size().unstack(fill_value=0)
        return stats

    def detect_outliers(self, summary_df, threshold=10):
        """Detects if any error count exceeds a set threshold."""
        # Simple threshold-based outlier detection for now
        outliers = summary_df[summary_df['count'] >= threshold]
        return outliers

    def get_historical_baseline(self, days=30):
        """Calculates average counts of E0, E1, E03 per process over the last N days."""
        files = self.get_log_files(hours=24 * days)
        if not files:
            return None
            
        # Group by day and process to find daily averages
        dfs = []
        for f in files:
            try:
                # Use filename to get date
                # ProdLog_YYMMDD.csv
                fname = os.path.basename(f)
                date_str = fname.split('_')[1].split('.')[0]
                
                df = pd.read_csv(f, encoding='utf-16', header=None, on_bad_lines='skip')
                df.columns = ['time', 'event_code', 'event_text'] + [f'extra_{i}' for i in range(len(df.columns)-3)]
                
                process_match = [part for part in f.split(os.sep) if "Process" in part]
                df['process'] = process_match[0] if process_match else "Unknown"
                df['date'] = date_str
                
                dfs.append(df[['date', 'process', 'event_code']])
            except Exception:
                continue
        
        if not dfs:
            return None
            
        full_df = pd.concat(dfs, ignore_index=True)
        # Daily counts per process and event
        daily_counts = full_df.groupby(['date', 'process', 'event_code']).size().reset_index(name='count')
        # Average counts
        baseline = daily_counts.groupby(['process', 'event_code'])['count'].mean().unstack(fill_value=0)
        return baseline

    def process_recent_data(self, window_hours=8, compare_historical=True):
        """Main entry point for calculating report data."""
        files = self.get_log_files(hours=window_hours)
        if not files:
            return None
            
        dfs = []
        for f in files:
            try:
                df = pd.read_csv(f, encoding='utf-16', header=None, on_bad_lines='skip')
                df.columns = ['time', 'event_code', 'event_text'] + [f'extra_{i}' for i in range(len(df.columns)-3)]
                
                process_match = [part for part in f.split(os.sep) if "Process" in part]
                df['process'] = process_match[0] if process_match else "Unknown"
                df['machine'] = settings.MACHINE_NAME
                
                df['error_desc'] = ""
                e03_mask = df['event_code'] == 'E03'
                if e03_mask.any() and 'extra_0' in df.columns:
                    df.loc[e03_mask, 'error_desc'] = df.loc[e03_mask, 'extra_0']
                
                dfs.append(df)
            except Exception:
                continue
                
        if not dfs:
            return None
            
        full_df = pd.concat(dfs, ignore_index=True)
        
        results = {
            'e03_summary': self.analyze_e03_repeats(full_df),
            'prod_stats': self.get_production_stats(full_df),
            'machine_name': settings.MACHINE_NAME,
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        if compare_historical:
            results['baseline'] = self.get_historical_baseline()
            
        return results
