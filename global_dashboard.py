"""
Global Dashboard: Polls all configured machine data_api.py sidecars and
presents a unified browser-accessible view of the entire factory floor.
"""
import os
import sys
import threading
import time
import logging
from datetime import datetime

import requests
from flask import Flask, jsonify, render_template
from flask_cors import CORS

# --- Path resolution for frozen (cx_Freeze) and source environments ---
if getattr(sys, 'frozen', False):
    base_dir = os.path.dirname(sys.executable)
    template_folder = os.path.join(base_dir, 'dashboard_templates')
    static_folder   = os.path.join(base_dir, 'dashboard_static')
    sys.path.append(base_dir)
    app = Flask(__name__, template_folder=template_folder, static_folder=static_folder)
else:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    app = Flask(__name__,
                template_folder=os.path.join(base_dir, 'dashboard_templates'),
                static_folder=os.path.join(base_dir, 'dashboard_static'))

CORS(app)

# Import AGENTS list from settings.yaml
try:
    sys.path.insert(0, base_dir)
    from modules.settings import AGENTS  # type: ignore
except Exception as e:
    logging.warning(f"Could not load AGENTS from settings: {e}. Using empty list.")
    AGENTS = []

# ── In-memory store (thread-safe) ──────────────────────────────────────────────

_store: dict = {}        # { agent_id: { name, url, status, data, last_seen } }
_lock = threading.Lock()

POLL_INTERVAL_S = 10     # seconds between polling cycles
REQUEST_TIMEOUT_S = 1.5  # max wait per machine (enforces Risk #2 mitigation)


# ── Background poller ───────────────────────────────────────────────────────────

def _poll_once():
    """Single polling pass across all configured agents."""
    for agent in AGENTS:
        agent_id  = agent.get('id')
        agent_url = agent.get('url')
        agent_name = agent.get('name', agent_id)

        if not agent_id or not agent_url:
            continue

        try:
            resp = requests.get(agent_url, timeout=REQUEST_TIMEOUT_S)
            if resp.status_code == 200:
                payload = resp.json()
                entry = {
                    'name':      agent_name,
                    'url':       agent_url,
                    'status':    payload.get('status', 'unknown'),
                    'data':      payload.get('data', {}),
                    'last_seen': datetime.now().strftime('%H:%M:%S')
                }
            else:
                entry = {
                    'name':    agent_name, 'url': agent_url,
                    'status':  'api_error',
                    'data':    {},
                    'last_seen': datetime.now().strftime('%H:%M:%S')
                }
        except requests.exceptions.Timeout:
            entry = {
                'name': agent_name, 'url': agent_url,
                'status': 'offline', 'data': {}, 'last_seen': '—'
            }
        except Exception as e:
            entry = {
                'name': agent_name, 'url': agent_url,
                'status': 'offline', 'data': {}, 'last_seen': '—'
            }
            logging.warning(f"Poll failed for {agent_id}: {e}")

        with _lock:
            _store[agent_id] = entry


def _poll_loop():
    """Daemon thread: populate the store immediately, then poll on interval."""
    logging.info("Global Dashboard poller started.")
    _poll_once()
    while True:
        time.sleep(POLL_INTERVAL_S)
        _poll_once()


# ── Routes ──────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    """Main screen — shows all machine cards."""
    return render_template('dashboard_index.html')


@app.route('/machine/<machine_id>')
def machine_detail(machine_id):
    """Drill-down page for a specific machine."""
    with _lock:
        if machine_id not in _store:
            return "Machine not found", 404
    return render_template('dashboard_machine.html', machine_id=machine_id)


@app.route('/api/machines')
def api_machines():
    """Returns summary list of all machines (for the main cards view)."""
    result = []
    with _lock:
        for mid, info in _store.items():
            kpis = info.get('data', {}).get('kpis', {})
            result.append({
                'id':            mid,
                'name':          info['name'],
                'status':        info['status'],
                'last_seen':     info['last_seen'],
                'total_produced': kpis.get('total_produced', 0),
                'total_scrap':    kpis.get('total_scrap', 0),
                'yield_rate':     kpis.get('yield_rate', 0.0),
            })
    return jsonify(result)


@app.route('/api/machine/<machine_id>')
def api_machine_detail(machine_id):
    """Returns full analytics payload for one machine (for the detail view)."""
    with _lock:
        agent = _store.get(machine_id)

    if not agent:
        return jsonify({'error': 'Machine not found'}), 404

    return jsonify({
        'id':       machine_id,
        'name':     agent['name'],
        'status':   agent['status'],
        'last_seen': agent['last_seen'],
        **agent.get('data', {})
    })


# ── Entry point ─────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    from modules.logging_setup import setup_logging
    setup_logging("global_dashboard")

    poller = threading.Thread(target=_poll_loop, daemon=True)
    poller.start()

    print("=== PLC Global Dashboard ===")
    print(f"Monitoring {len(AGENTS)} machine(s).")
    print("Access via: http://0.0.0.0:8080")
    app.run(host='0.0.0.0', port=8080, debug=False)
