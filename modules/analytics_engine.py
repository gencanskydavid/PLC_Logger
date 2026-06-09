import pandas as pd
import datetime
import os
import logging

class AnalyticsEngine:
    """
    Parses ProdLog_*.csv files to generate actionable manufacturing KPIs.
    Reads files safely to avoid OS locks with the active logger.
    """
    def __init__(self):
        self.encoding = 'utf-16'  # Matches logger.py encoding
        self.column_names = ['time', 'event_code', 'event_text', 'data', 'flags']

    def analyze_file(self, file_path: str) -> dict:
        """
        Reads a specific CSV log file and calculates metrics:
        Total Output (E0), Input (E1), Scrap (E2), and Top 5 Errors (E03).
        """
        if not os.path.exists(file_path):
            return {"status": "error", "message": "File not found"}

        try:
            # Read CSV safely. on_bad_lines='skip' handles partial writes.
            df = pd.read_csv(
                file_path, 
                names=self.column_names, 
                encoding=self.encoding, 
                on_bad_lines='skip',
                engine='python' # Python engine is more robust for malformed lines
            )
        except Exception as e:
            logging.error(f"Analytics Engine failed to read file: {e}")
            return {"status": "error", "message": "Could not read file (locked or corrupted)"}

        if df.empty:
            return {"status": "success", "message": "File is empty", "data": self._empty_result()}

        # 1. KPIs (Big Numbers)
        # E0 = Production, E1 = Quantity/Input, E2 = NG/Scrap
        e0_count = int((df['event_code'] == 'E0').sum())
        e1_count = int((df['event_code'] == 'E1').sum())
        e2_count = int((df['event_code'] == 'E2').sum())

        yield_rate = 0.0
        if e0_count > 0:
            yield_rate = round(((e0_count - e2_count) / e0_count) * 100, 2)
            if yield_rate < 0: yield_rate = 0.0 # Sanity check

        # 2. Error Pareto (Top 5 Issues)
        # For E03, column 'data' contains the error description
        errors_df = df[df['event_code'] == 'E03']
        top_errors = []
        
        if not errors_df.empty:
            # Group by the error description and count
            error_counts = errors_df['data'].value_counts().head(5)
            for desc, count in error_counts.items():
                top_errors.append({
                    "description": str(desc),
                    "count": int(count)
                })

        # 3. Hourly Pulse (Timeline)
        # Convert time column to actual datetime
        df['time'] = pd.to_datetime(df['time'], format='%y/%m/%d %H:%M:%S', errors='coerce')
        
        # Drop rows where time couldn't be parsed
        timeline_df = df.dropna(subset=['time']).copy()
        
        # Create an 'hour' column (e.g., '08:00')
        timeline_df['hour'] = timeline_df['time'].dt.strftime('%H:00')
        
        # Group by hour and count E0 and E2
        hourly_stats = []
        if not timeline_df.empty:
            grouped = timeline_df.groupby('hour')
            for hour, group in grouped:
                hour_e0 = int((group['event_code'] == 'E0').sum())
                hour_e2 = int((group['event_code'] == 'E2').sum())
                hour_e03 = int((group['event_code'] == 'E03').sum())
                
                hourly_stats.append({
                    "hour": hour,
                    "produced": hour_e0,
                    "scrap": hour_e2,
                    "errors": hour_e03
                })

        return {
            "status": "success",
            "data": {
                "kpis": {
                    "total_produced": e0_count,
                    "total_input": e1_count,
                    "total_scrap": e2_count,
                    "yield_rate": yield_rate
                },
                "top_errors": top_errors,
                "timeline": hourly_stats
            }
        }

    def analyze_batch(self, file_paths: list[str]) -> dict:
        """
        Analyzes multiple files and merges their results into a single KPI report.
        For multi-file ranges, timeline entries are keyed by 'YYYY-MM-DD HH:00'
        and a daily_summary is provided for coarser views.
        """
        results = []
        for fp in file_paths:
            res = self.analyze_file(fp)
            if res.get('status') != 'success':
                results.append(res)
                continue
            # Extract date from filename: ProdLog_YYMMDD.csv
            basename = os.path.basename(fp)
            import re
            m = re.search(r'ProdLog_(\d{6})', basename)
            date_prefix = ''
            if m:
                yy, mm, dd = m.group(1)[:2], m.group(1)[2:4], m.group(1)[4:6]
                date_prefix = f'20{yy}-{mm}-{dd}'
            # Prefix each timeline entry with the date
            if date_prefix and 'data' in res:
                for t in res['data'].get('timeline', []):
                    t['hour'] = f"{date_prefix} {t['hour']}"
            results.append(res)

        merged = self.merge_results(results)

        # Build daily summary from the detailed timeline
        daily = {}
        for t in merged.get('timeline', []):
            day = t['hour'].split(' ')[0] if ' ' in t['hour'] else 'today'
            if day not in daily:
                daily[day] = {'date': day, 'produced': 0, 'scrap': 0, 'errors': 0}
            daily[day]['produced'] += t['produced']
            daily[day]['scrap'] += t['scrap']
            daily[day]['errors'] += t['errors']
        merged['daily_summary'] = sorted(daily.values(), key=lambda x: x['date'])

        return {
            "status": "success",
            "active_files": len(file_paths),
            "data": merged
        }

    def merge_results(self, results: list[dict]) -> dict:
        """
        Aggregates KPIs, Errors, and Timelines from multiple analysis results.
        """
        master = self._empty_result()
        
        for res in results:
            if res.get("status") != "success":
                continue
                
            data = res.get("data", {})
            
            # 1. Sum KPIs
            kpis = data.get("kpis", {})
            master["kpis"]["total_produced"] += kpis.get("total_produced", 0)
            master["kpis"]["total_input"] += kpis.get("total_input", 0)
            master["kpis"]["total_scrap"] += kpis.get("total_scrap", 0)
            
            # 2. Merge Top Errors
            for err in data.get("top_errors", []):
                existing = next((e for e in master["top_errors"] if e["description"] == err["description"]), None)
                if existing:
                    existing["count"] += err["count"]
                else:
                    master["top_errors"].append(err.copy())
                    
            # 3. Merge Timeline
            for t_entry in data.get("timeline", []):
                existing = next((e for e in master["timeline"] if e["hour"] == t_entry["hour"]), None)
                if existing:
                    existing["produced"] += t_entry["produced"]
                    existing["scrap"] += t_entry["scrap"]
                    existing["errors"] += t_entry["errors"]
                else:
                    master["timeline"].append(t_entry.copy())
                    
        # Recalculate Yield Rate
        prod = master["kpis"]["total_produced"]
        scrap = master["kpis"]["total_scrap"]
        if prod > 0:
            y = round(((prod - scrap) / prod) * 100, 2)
            master["kpis"]["yield_rate"] = max(0.0, y)

        # Sort Errors (Top 5) and Timeline (Chronological)
        master["top_errors"] = sorted(master["top_errors"], key=lambda x: x["count"], reverse=True)[:5]
        master["timeline"] = sorted(master["timeline"], key=lambda x: x["hour"])
        
        return master

    def _empty_result(self) -> dict:
        return {
            "kpis": {
                "total_produced": 0,
                "total_input": 0,
                "total_scrap": 0,
                "yield_rate": 0.0
            },
            "top_errors": [],
            "timeline": []
        }
