import requests
import time
import os
from datetime import datetime

# Configure your machine agents here
AGENTS = [
    {"name": "PLC Station 1", "url": "http://127.0.0.1:4197/status"},
    # {"name": "PLC Station 2", "url": "http://192.168.1.51:4197/status"},
]

def clear_console():
    os.system('cls' if os.name == 'nt' else 'clear')

def fetch_agent_status(agent):
    try:
        response = requests.get(agent['url'], timeout=2)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        return {"status": "OFFLINE", "error": str(e)}
    return {"status": "ERROR"}

def display_dashboard():
    while True:
        clear_console()
        print("="*80)
        print(f" PLC LOGGER GLOBAL DASHBOARD - {datetime.now().strftime('%H:%M:%S')} ")
        print("="*80)
        print(f"{'Machine Name':<20} | {'Status':<10} | {'E03 Errors':<10} | {'Last Update'}")
        print("-" * 80)
        
        for agent in AGENTS:
            name = agent['name']
            data = fetch_agent_status(agent)
            
            if "error" in data or data.get("status") == "OFFLINE":
                print(f"{name:<20} | {'OFFLINE':<10} | {'--':<10} | {'N/A'}")
            else:
                status = "OK" if data.get('e03_count', 0) < 5 else "WARNING"
                e03_count = data.get('e03_count', 0)
                timestamp = data.get('timestamp', 'Unknown').split(' ')[1] # Just time part
                print(f"{name:<20} | {status:<10} | {e03_count:<10} | {timestamp}")
        
        print("\n" + "="*80)
        print(" [Ctrl+C to Exit] Polling every 10 seconds...")
        time.sleep(10)

if __name__ == "__main__":
    try:
        # Check if requests is installed
        import requests
    except ImportError:
        print("Error: 'requests' library is required for the Dashboard.")
        print("Install it with: pip install requests")
        exit(1)
        
    display_dashboard()
