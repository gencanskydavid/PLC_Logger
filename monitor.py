"""
Operator console for the PLC Logger service (built as PLCLoggerMonitor.exe).
Shows live messages (events in EVENT_PRINT_LIST, e.g. E03) and warns when the service is not running.
Closing this window does not stop logging. Started at user logon by install_service.bat.
"""
import os
import time

import win32service
import win32serviceutil

from modules.utils import app_dir, get_date

SERVICE_NAME = "PLCLogger"
POLL_SECONDS = 2


def service_running():
    try:
        return win32serviceutil.QueryServiceStatus(SERVICE_NAME)[1] == win32service.SERVICE_RUNNING
    except Exception:
        return False  # not installed / no access


def main():
    os.system("title PLC Logger monitor")
    print("PLC Logger monitor - closing this window does NOT stop logging.\n")
    live_dir = os.path.join(app_dir(), 'sys_log')
    current_path, offset, was_running = None, 0, None

    while True:
        path = os.path.join(live_dir, f"live_{get_date('file')}.log")
        if path != current_path:
            # First start: show only new messages. New day: show the new file from the beginning.
            offset = os.path.getsize(path) if current_path is None and os.path.exists(path) else 0
            current_path = path
        try:
            with open(path, "r", encoding="utf-8") as file:
                file.seek(offset)
                text = file.read()
                offset = file.tell()
            if text:
                print(text, end="", flush=True)
        except FileNotFoundError:
            pass

        running = service_running()
        if running != was_running:
            if running:
                print("[OK] PLC Logger service is running.")
            else:
                print("[WARNING] PLC Logger service is NOT running - PLC data is not being logged! Call maintenance.")
            was_running = running

        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
