import os
import sys
import glob
from functools import wraps
from flask import Flask, jsonify, request
from flask_cors import CORS

# Ensure imports work whether frozen or running from source
if getattr(sys, 'frozen', False):
    base_dir = os.path.dirname(sys.executable)
    sys.path.append(base_dir)
else:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules.utils import get_date
from modules.analytics_engine import AnalyticsEngine
try:
    from modules.logger import DEFAULT_PATH
except ImportError:
    import platform
    system = platform.system()
    DEFAULT_PATH = "C:/ShareData" if system == "Windows" else "/Users/げんちゃん/Server"

app = Flask(__name__)
CORS(app)
engine = AnalyticsEngine()

# ── API Key authentication ───────────────────────────────────────────────────────
# Load the key from settings (falls back to None = auth disabled for local-only use)
try:
    _API_KEY: str | None = getattr(__import__('modules.settings', fromlist=['settings']), 'DATA_API_KEY', None)
except Exception:
    _API_KEY = None


def _require_api_key(f):
    """Decorator: enforces X-API-Key header when DATA_API_KEY is configured."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if _API_KEY:  # Only enforce when a key is actually set
            provided = request.headers.get('X-API-Key', '')
            if provided != _API_KEY:
                return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated

def find_todays_logs() -> list:
    """
    Scans the DEFAULT_PATH for all ProdLog CSVs created today across all processes/models.
    """
    folder_date = get_date('folder')
    file_date = get_date('file')
    file_name = f"ProdLog_{file_date}.csv"
    
    # Path pattern: DEFAULT_PATH/Process*/EasyProgram/Production inf/*/ProdLog/YYMM/ProdLog_YYMMDD.csv
    search_pattern = os.path.join(DEFAULT_PATH, "Process*", "EasyProgram", "Production inf", "*", "ProdLog", folder_date, file_name)
    return glob.glob(search_pattern)

# ── Historical endpoints (Option A) ─────────────────────────────────────────────

def _discover_log_files(root: str) -> dict:
    """
    Scans the data root and returns a nested tree of all ProdLog CSV files.
    Structure: { ProcessName: { ModelName: { MonthFolder: [FileList] } } }
    Replicates the same logic as analytics_viewer.discover_log_files() so the
    office-side viewer can call this over HTTP instead of reading the filesystem.
    """
    pattern = os.path.join(root, '**', 'ProdLog_*.csv')
    found = glob.glob(pattern, recursive=True)
    tree = {}
    for path in sorted(found, reverse=True):
        norm = path.replace('\\', '/')
        parts = norm.split('/')
        try:
            proc_idx = next(i for i, p in enumerate(parts) if p.startswith('Process'))
            proc_name = parts[proc_idx]
            prod_inf_idx = next(i for i, p in enumerate(parts) if p == 'Production inf')
            model_name = parts[prod_inf_idx + 1]
            month_folder = parts[-2]
            filename = parts[-1]
        except (StopIteration, IndexError):
            proc_name, model_name, month_folder = 'Other', 'General', 'Unknown'
            filename = os.path.basename(path)
        stat = os.stat(path)
        tree.setdefault(proc_name, {}).setdefault(model_name, {}).setdefault(month_folder, []).append({
            'path':     path,
            'filename': filename,
            'size_kb':  round(stat.st_size / 1024, 1),
        })
    return tree


@app.route('/api/files')
@_require_api_key
def api_files():
    """Returns a nested tree of all historical ProdLog CSVs on this Edge PC."""
    root = request.args.get('root', DEFAULT_PATH)
    if not os.path.isdir(root):
        return jsonify({'error': f'Data root not found: {root}', 'files': {}})
    return jsonify({'files': _discover_log_files(root), 'root': root})


@app.route('/api/analyze', methods=['GET', 'POST'])
@_require_api_key
def api_analyze():
    """
    Analyzes one or more historical CSV files on this Edge PC.
    GET  ?path=<absolute_path>            → single-file analysis
    POST {"paths": [<path1>, <path2>...]} → batch / range analysis
    """
    if request.method == 'POST':
        body = request.get_json(silent=True) or {}
        paths = body.get('paths', [])
        if not paths:
            return jsonify({'status': 'error', 'message': 'No paths provided'}), 400
        # Validate every path before processing
        safe_paths = []
        for p in paths:
            p = os.path.normpath(p)
            if p.endswith('.csv') and os.path.isfile(p):
                safe_paths.append(p)
        if not safe_paths:
            return jsonify({'status': 'error', 'message': 'No valid files found'}), 404
        return jsonify(engine.analyze_batch(safe_paths))
    else:
        file_path = request.args.get('path', '')
        if not file_path:
            return jsonify({'status': 'error', 'message': 'No file path provided'}), 400
        file_path = os.path.normpath(file_path)
        if not file_path.endswith('.csv') or not os.path.isfile(file_path):
            return jsonify({'status': 'error', 'message': 'File not found or invalid'}), 404
        result = engine.analyze_file(file_path)
        result['filename'] = os.path.basename(file_path)
        return jsonify(result)


@app.route('/api/status')
@_require_api_key
def status():
    """
    Main endpoint polled by the Global Dashboard.
    """
    try:
        log_files = find_todays_logs()
        if not log_files:
            return jsonify({
                "status": "warning", 
                "message": "No production logs found for today",
                "data": engine._empty_result()
            })

        # Process all found files and merge results via the engine
        file_results = [engine.analyze_file(f) for f in log_files]
        master_data = engine.merge_results(file_results)
        
        return jsonify({
            "status": "success",
            "active_files": len(log_files),
            "data": master_data
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

if __name__ == '__main__':
    from modules.logging_setup import setup_logging
    setup_logging("data_api")
    
    print("=== PLC Data API Sidecar ===")
    print("Listening on http://0.0.0.0:5000/api/status")
    # Turn off debug to prevent werkzeug reloading, which can cause issues with CX_Freeze
    app.run(host='0.0.0.0', port=5000, debug=False)
