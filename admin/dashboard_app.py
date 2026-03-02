from flask import Flask, render_template, jsonify, abort
from flask_cors import CORS
import requests
import threading
import time
import logging
from datetime import datetime

app = Flask(__name__)
CORS(app)

# Configuration: List of machine agents to poll
# Each agent exposes a /status and a /detail endpoint on port+100
AGENTS = [
    {"id": "machine_1", "name": "PLC Station 1", "url": "http://127.0.0.1:4197/status"},
    # {"id": "machine_2", "name": "PLC Station 2", "url": "http://192.168.1.51:4197/status"},
]

# Global store for latest agent data (summary)
agent_data_store = {}
lock = threading.Lock()


def _poll_once():
    """Single polling pass — shared by startup and loop."""
    for agent in AGENTS:
        try:
            response = requests.get(agent['url'], timeout=2)
            if response.status_code == 200:
                data = response.json()
                data['status'] = 'ONLINE'
                data['last_seen'] = datetime.now().strftime("%H:%M:%S")
            else:
                data = {'status': 'ERROR', 'error': f'HTTP {response.status_code}'}
        except Exception as e:
            data = {'status': 'OFFLINE', 'error': str(e)}

        with lock:
            agent_data_store[agent['id']] = {
                'name': agent['name'],
                'url': agent['url'],
                'data': data
            }


def poll_agents():
    """Background thread: poll immediately, then every 10 s."""
    logging.info("Starting background poller...")
    _poll_once()                # populate store right away
    while True:
        time.sleep(10)
        _poll_once()


# ── Pages ──────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    """Global overview page."""
    return render_template('index.html')


@app.route('/machine/<machine_id>')
def machine_detail(machine_id):
    """Single-machine detail page."""
    with lock:
        if machine_id not in agent_data_store:
            abort(404)
    return render_template('machine.html')


# ── API ────────────────────────────────────────────────────────────────────────

@app.route('/api/status')
def get_status():
    """Returns summary status for all agents."""
    with lock:
        return jsonify(agent_data_store)


@app.route('/api/machine/<machine_id>')
def get_machine_detail(machine_id: str):
    """
    Returns richer analytics for a single machine.
    Re-queries the agent live so the detail view is always fresh.
    """
    with lock:
        agent: dict | None = agent_data_store.get(machine_id)

    if not agent:
        abort(404)

    agent_url: str = agent['url']            # e.g. http://host:4197/status
    agent_name: str = agent['name']
    cached_data: dict = agent['data']        # fallback if live request fails

    # Re-fetch live data for the detail view
    try:
        live_resp = requests.get(agent_url, timeout=3)
        live_data: dict = live_resp.json() if live_resp.status_code == 200 else cached_data
    except Exception:
        live_data = cached_data

    e03_count: int = int(live_data.get('e03_count', 0))
    prod_volume: dict = live_data.get('prod_volume', {}) or {}

    # Flatten prod_volume -> list of rows for easy table rendering
    rows: list[dict] = []
    for event_type, processes in prod_volume.items():
        if isinstance(processes, dict):
            for process, count in processes.items():
                rows.append({'process': process, 'event': event_type, 'count': count})
        else:
            rows.append({'process': '—', 'event': event_type, 'count': processes})

    return jsonify({
        'machine_id': machine_id,
        'name': agent_name,
        'status': live_data.get('status', 'UNKNOWN'),
        'timestamp': live_data.get('timestamp', '—'),
        'e03_count': e03_count,
        'prod_rows': rows,
    })


@app.route('/api/agents')
def list_agents():
    """Returns a list of configured agent IDs and names."""
    result = []
    with lock:
        for aid, info in agent_data_store.items():
            result.append({'id': aid, 'name': info['name']})
    return jsonify(result)


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    poller_thread = threading.Thread(target=poll_agents, daemon=True)
    poller_thread.start()

    print("=== PLC Web Dashboard Server Starting ===")
    print("Access via: http://127.0.0.1:5000")
    app.run(host='0.0.0.0', port=5000, debug=False)
