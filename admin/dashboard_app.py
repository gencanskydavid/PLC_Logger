"""
Web Dashboard application for the PLC Logger.
Provides a central Flask-based interface to monitor multiple PLC agents in real-time.
Features background polling, detailed machine analytics, and a demo mode.
"""
import os
import sys
import threading
import time
import logging
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, abort
import requests
from flask_cors import CORS
from modules.core.utils import sanitize_sys_path

# Immediate path isolation for frozen environment
sanitize_sys_path()

from modules.core import settings

# Robust path resolution for frozen cx_Freeze environment
if getattr(sys, 'frozen', False):
    # When frozen, templates are in the same directory as the executable
    base_dir = os.path.dirname(sys.executable)
    template_folder = os.path.join(base_dir, 'templates')
    static_folder = os.path.join(base_dir, 'static') # Fallback if needed
    app = Flask(__name__, template_folder=template_folder, static_folder=static_folder)
    # DEBUG: Print paths for console verification
    print(f"Frozen Environment Detected.")
    print(f"Executable Path: {sys.executable}")
    print(f"Template Folder: {template_folder}")
    # Add root to sys.path for modules to be found
    sys.path.append(base_dir)
else:
    app = Flask(__name__)
    # Add project root to sys.path when running from source
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CORS(app)
from modules.core import settings

# Configuration: List of machine agents to poll from settings.yaml
AGENTS = settings.AGENTS

# Global store for latest agent data (summary)
agent_data_store = {}
lock = threading.Lock()


def _poll_once():
    """
    Executes a single polling cycle across all configured agents.
    Updates the global agent_data_store with the latest retrieved metrics.
    """
    for agent in AGENTS:
        agent_id = agent.get('id')
        agent_url = agent.get('url')
        agent_name = agent.get('name')
        
        if not agent_id or not agent_url:
            continue

        try:
            response = requests.get(agent_url, timeout=2)
            if response.status_code == 200:
                data = response.json()
                data['status'] = 'ONLINE'
                data['last_seen'] = datetime.now().strftime("%H:%M:%S")
            else:
                data = {'status': 'ERROR', 'error': f'HTTP {response.status_code}'}
        except Exception as e:
            data = {'status': 'OFFLINE', 'error': str(e)}

        with lock:
            agent_data_store[agent_id] = {
                'name': agent_name,
                'url': agent_url,
                'data': data
            }


def poll_agents():
    """
    Background worker thread function that continuously polls configured agents.
    Runs an initial poll on startup, then sleeps for a defined interval (10s).
    """
    logging.info("Starting background poller...")
    _poll_once()                # populate store right away
    while True:
        time.sleep(10)
        _poll_once()


# ── Pages ──────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    """
    Renders the global overview dashboard page showing all connected machines.
    """
    return render_template('index.html')


@app.route('/machine/<machine_id>')
def machine_detail(machine_id):
    """
    Renders the detailed view page for a specific machine.

    Args:
        machine_id (str): Unique identifier for the machine/agent.
    """
    if machine_id == 'demo':
        return render_template('machine.html')
    with lock:
        if machine_id not in agent_data_store:
            abort(404)
    return render_template('machine.html')


# ── API ────────────────────────────────────────────────────────────────────────

@app.route('/api/status')
def get_status():
    """
    API endpoint returning a JSON summary of all machines and their current states.
    """
    with lock:
        return jsonify(agent_data_store)


@app.route('/api/machine/<machine_id>')
def get_machine_detail(machine_id: str):
    """
    Returns richer analytics for a single machine.
    Uses the background poller's cached data for better response times and lower server load.
    """
    if machine_id == 'demo':
        return get_machine_demo()
        
    with lock:
        agent: dict | None = agent_data_store.get(machine_id)

    if not agent:
        abort(404)

    agent_name: str = agent['name']
    cached_data: dict = agent['data']

    # Use the data already fetched by the background poller
    status = cached_data.get('status', 'UNKNOWN')
    timestamp = cached_data.get('timestamp', '—')
    e03_count = int(cached_data.get('e03_count', 0))
    prod_volume = cached_data.get('prod_volume', {}) or {}

    # Flatten prod_volume -> list of rows for easy table rendering
    rows: list[dict] = []
    # prod_volume might be a dict of dicts or a simple dict depending on AnalyticsEngine
    # { 'E0': {'Process1': 10, 'Process2': 5}, 'E1': {...} }
    for event_type, value in prod_volume.items():
        if isinstance(value, dict):
            for process, count in value.items():
                rows.append({'process': process, 'event': event_type, 'count': count})
        else:
            rows.append({'process': '—', 'event': event_type, 'count': value})

    # Extract new enriched data
    timeline = cached_data.get('timeline', [])
    e03_summary = cached_data.get('e03_summary', [])
    baseline = cached_data.get('baseline', {})

    return jsonify({
        'machine_id': machine_id,
        'name': agent_name,
        'status': status,
        'timestamp': timestamp,
        'e03_count': e03_count,
        'prod_rows': rows,
        'timeline': timeline,
        'e03_summary': e03_summary,
        'baseline': baseline
    })


@app.route('/api/agents')
def list_agents():
    """
    API endpoint returning a simple list of configured agent IDs and friendly names.
    """
    result = []
    with lock:
        for aid, info in agent_data_store.items():
            result.append({'id': aid, 'name': info['name']})
    return jsonify(result)


@app.route('/machine/demo')
def machine_demo():
    """
    Renders the machine detail page in standalone demo mode.
    """
    return render_template('machine.html')


@app.route('/api/machine/demo')
def get_machine_demo():
    """
    API endpoint returning comprehensive mock data for UI and layout testing.
    Useful when no live PLC agents are available during development.
    """
    import random
    now = datetime.now()

    # Simulate 8 hours of hourly event data
    base_hour = now.replace(minute=0, second=0, microsecond=0)
    timeline = []
    for h in range(8):
        hour_ts = base_hour - timedelta(hours=7 - h)
        e0  = random.randint(20, 60)
        e1  = e0 - random.randint(0, 5)
        e03 = random.randint(0, 8) if h in [2, 5, 6] else random.randint(0, 2)
        timeline.append({'hour': hour_ts.strftime('%H:00'), 'E0': e0, 'E1': e1, 'E03': e03})

    # Top recurring errors
    e03_summary = [
        {'process': 'Process1', 'error_desc': 'Sensor overload — axis 3', 'count': 14},
        {'process': 'Process2', 'error_desc': 'Air pressure low',          'count': 9},
        {'process': 'Process1', 'error_desc': 'Timeout — gripper release',  'count': 5},
        {'process': 'Process3', 'error_desc': 'Vision system mismatch',     'count': 2},
    ]

    # Production rows
    prod_rows = [
        {'process': 'Process1', 'event': 'E0', 'count': 312},
        {'process': 'Process1', 'event': 'E1', 'count': 308},
        {'process': 'Process2', 'event': 'E0', 'count': 245},
        {'process': 'Process2', 'event': 'E1', 'count': 243},
        {'process': 'Process3', 'event': 'E0', 'count': 189},
        {'process': 'Process3', 'event': 'E1', 'count': 185},
    ]

    # 30-day baseline
    baseline = {
        'E0':  {'Process1': 290.4, 'Process2': 230.1, 'Process3': 175.8},
        'E1':  {'Process1': 285.7, 'Process2': 228.3, 'Process3': 172.2},
        'E03': {'Process1': 11.2,  'Process2': 6.5,   'Process3': 1.9},
    }

    return jsonify({
        'machine_id':   'demo',
        'name':         'DEMO — PLC Station 1',
        'status':       'ONLINE',
        'timestamp':    now.strftime('%Y-%m-%d %H:%M:%S'),
        'e03_count':    sum(e['count'] for e in e03_summary),
        'prod_rows':    prod_rows,
        'timeline':     timeline,
        'e03_summary':  e03_summary,
        'baseline':     baseline,
    })


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    poller_thread = threading.Thread(target=poll_agents, daemon=True)
    poller_thread.start()

    print("=== PLC Web Dashboard Server Starting ===")
    print(f"Configured Agents: {len(AGENTS)}")
    print("Access via: http://127.0.0.1:5000")
    app.run(host='0.0.0.0', port=5000, debug=False)
