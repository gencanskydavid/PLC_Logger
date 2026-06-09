"""
Offline Analytics Viewer: A standalone tool that allows users to select any
historical ProdLog CSV file and view a full analytics dashboard for that date.

Local mode  (default)  : reads CSV files directly from this machine's filesystem.
Remote mode (--remote) : delegates all file discovery and analysis to a remote
                         data_api.py sidecar running on an Edge PC over HTTP.
                         No network file shares (SMB) are required.

Usage:
    python analytics_viewer.py                                  # local mode
    python analytics_viewer.py --remote http://192.168.1.10:5000            # remote, no auth
    python analytics_viewer.py --remote http://192.168.1.10:5000 --api-key SECRET
"""
import argparse
import os
import sys
import glob
import platform

import requests
from flask import Flask, jsonify, render_template, request

# --- Path resolution for frozen (cx_Freeze) and source environments ---
if getattr(sys, 'frozen', False):
    base_dir = os.path.dirname(sys.executable)
    sys.path.append(base_dir)
    template_folder = os.path.join(base_dir, 'dashboard_templates')
    static_folder   = os.path.join(base_dir, 'dashboard_static')
    app = Flask(__name__, template_folder=template_folder, static_folder=static_folder)
else:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, base_dir)
    app = Flask(__name__,
                template_folder=os.path.join(base_dir, 'dashboard_templates'),
                static_folder=os.path.join(base_dir, 'dashboard_static'))

from modules.analytics_engine import AnalyticsEngine  # type: ignore

engine = AnalyticsEngine()

# Default data root (same as logger.py)
system = platform.system()
DEFAULT_DATA_ROOT = "C:/ShareData" if system == "Windows" else "/Users/げんちゃん/Server"

# ── Remote mode state (populated by CLI args) ────────────────────────────────────
_remote_base_url: str | None = None   # e.g. "http://192.168.1.10:5000"
_remote_api_key:  str | None = None   # value for X-API-Key header


def _remote_headers() -> dict:
    """Returns auth headers for remote requests when an API key is configured."""
    return {'X-API-Key': _remote_api_key} if _remote_api_key else {}


# ── Local file discovery (used in local mode only) ───────────────────────────────

def discover_log_files(root: str) -> dict:
    """
    Scans the data root and returns a nested tree of all ProdLog CSV files.
    Structure: { ProcessName: { ModelName: { MonthFolder: [FileList] } } }
    """
    pattern = os.path.join(root, "**", "ProdLog_*.csv")
    found = glob.glob(pattern, recursive=True)

    tree = {}

    for path in sorted(found, reverse=True):
        norm_path = path.replace('\\', '/')
        parts = norm_path.split('/')

        # Folder structure: .../ProcessN/EasyProgram/Production inf/ModelName/ProdLog/YYMM/ProdLog_YYMMDD.csv
        try:
            proc_idx = next(i for i, p in enumerate(parts) if p.startswith('Process'))
            proc_name = parts[proc_idx]

            prod_inf_idx = next(i for i, p in enumerate(parts) if p == 'Production inf')
            model_name = parts[prod_inf_idx + 1]

            month_folder = parts[-2]
            filename = parts[-1]

            tree.setdefault(proc_name, {}).setdefault(model_name, {}).setdefault(month_folder, [])
            stat = os.stat(path)
            tree[proc_name][model_name][month_folder].append({
                'path':     path,
                'filename': filename,
                'size_kb':  round(stat.st_size / 1024, 1),
            })
        except (StopIteration, IndexError):
            # Fallback for unexpected structures
            proc_name, model_name, month_folder = 'Other', 'General', 'Unknown'
            tree.setdefault(proc_name, {}).setdefault(model_name, {}).setdefault(month_folder, [])
            tree[proc_name][model_name][month_folder].append({
                'path':     path,
                'filename': os.path.basename(path),
                'size_kb':  round(os.stat(path).st_size / 1024, 1),
            })

    return tree


# ── Routes ───────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    """Renders the file-picker home page."""
    return render_template('viewer_index.html')


@app.route('/api/files')
def api_files():
    """Returns a list of all discoverable log files.

    Local mode : scans this machine's filesystem.
    Remote mode: proxies the request to the Edge PC's data_api /api/files endpoint.
    """
    root = request.args.get('root', DEFAULT_DATA_ROOT)

    if _remote_base_url:
        # ── Remote mode ──────────────────────────────────────────────────
        try:
            resp = requests.get(
                f'{_remote_base_url}/api/files',
                params={'root': root},
                headers=_remote_headers(),
                timeout=10,
            )
            if resp.status_code == 401:
                return jsonify({'error': 'Remote API: Unauthorized (check --api-key)', 'files': {}}), 401
            return jsonify(resp.json())
        except Exception as exc:
            return jsonify({'error': f'Remote unreachable: {exc}', 'files': {}})

    # ── Local mode ───────────────────────────────────────────────────────
    if not os.path.isdir(root):
        return jsonify({'error': f'Data root not found: {root}', 'files': {}})
    return jsonify({'files': discover_log_files(root), 'root': root})


@app.route('/api/analyze', methods=['GET', 'POST'])
def api_analyze():
    """Runs the AnalyticsEngine against the requested CSV file path(s).

    GET  ?path=<path>             single file
    POST {"paths": [...]}         batch / range

    Local mode : reads files on this machine.
    Remote mode: proxies the request to the Edge PC's data_api /api/analyze endpoint.
    """
    if _remote_base_url:
        # ── Remote mode ──────────────────────────────────────────────────
        try:
            if request.method == 'POST':
                body = request.get_json(silent=True) or {}
                resp = requests.post(
                    f'{_remote_base_url}/api/analyze',
                    json=body,
                    headers=_remote_headers(),
                    timeout=30,
                )
            else:
                resp = requests.get(
                    f'{_remote_base_url}/api/analyze',
                    params={'path': request.args.get('path', '')},
                    headers=_remote_headers(),
                    timeout=30,
                )
            if resp.status_code == 401:
                return jsonify({'status': 'error', 'message': 'Remote API: Unauthorized'}), 401
            return jsonify(resp.json()), resp.status_code
        except Exception as exc:
            return jsonify({'status': 'error', 'message': f'Remote unreachable: {exc}'}), 502

    # ── Local mode ───────────────────────────────────────────────────────
    if request.method == 'POST':
        body = request.get_json(silent=True) or {}
        paths = body.get('paths', [])
        if not paths:
            return jsonify({'status': 'error', 'message': 'No paths provided'}), 400
        safe_paths = [os.path.normpath(p) for p in paths if os.path.normpath(p).endswith('.csv') and os.path.isfile(os.path.normpath(p))]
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


# ── Entry point ──────────────────────────────────────────────────────────────────

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='PLC Analytics Viewer')
    parser.add_argument(
        '--remote', metavar='URL',
        help='Base URL of a remote data_api.py sidecar (e.g. http://192.168.1.10:5000). '
             'When set, all file discovery and analysis are delegated to that machine.',
        default=None,
    )
    parser.add_argument(
        '--api-key', metavar='SECRET',
        help='API key to include in X-API-Key header for remote requests.',
        default=None,
    )
    parser.add_argument('--port', type=int, default=8090, help='Local viewer port (default: 8090)')
    return parser.parse_args()


if __name__ == '__main__':
    import webbrowser
    import threading
    from modules.logging_setup import setup_logging

    args = _parse_args()
    _remote_base_url = args.remote.rstrip('/') if args.remote else None
    _remote_api_key  = args.api_key

    # Initialize robust operational logging
    setup_logging("analytics_viewer")

    mode_label = f"REMOTE → {_remote_base_url}" if _remote_base_url else f"LOCAL → {DEFAULT_DATA_ROOT}"
    print("=== PLC Analytics Viewer ===")
    print(f"Mode:     {mode_label}")
    print(f"Browser:  http://127.0.0.1:{args.port}")

    threading.Timer(1.0, lambda: webbrowser.open(f'http://127.0.0.1:{args.port}')).start()
    app.run(host='127.0.0.1', port=args.port, debug=False)
