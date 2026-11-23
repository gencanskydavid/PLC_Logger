"""
Operator console for the PLC Logger service (built as PLCLoggerMonitor.exe).
Shows live messages (events in EVENT_PRINT_LIST, e.g. E03) and warns when the service is not running.
Closing this window does not stop logging. Started at user logon by install_service.bat.
"""
import os
import sys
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


def print_new_lines(path, offset):
    """Prints complete lines added to `path` after byte `offset`; returns the new offset."""
    try:
        with open(path, "rb") as file:
            file.seek(offset)
            data = file.read()
    except OSError:  # not created yet, or briefly locked
        return offset
    end = data.rfind(b"\n") + 1  # a line still being written is printed next time
    if end:
        print(data[:end].decode("utf-8", errors="replace"), end="", flush=True)
    return offset + end


def main():
    sys.stdout.reconfigure(errors="replace")  # never crash on characters the output can't show
    os.system("title PLC Logger monitor")
    print("PLC Logger monitor - closing this window does NOT stop logging.\n")
    live_dir = os.path.join(app_dir(), 'sys_log')
    current_path, offset, was_running = None, 0, None

    while True:
        path = os.path.join(live_dir, f"live_{get_date('file')}.log")
        if path != current_path:
            if current_path is None:
                # First start: show only new messages
                offset = os.path.getsize(path) if os.path.exists(path) else 0
            else:
                # New day: finish the previous day's file, then show the new one from the beginning
                print_new_lines(current_path, offset)
                offset = 0
            current_path = path
        offset = print_new_lines(path, offset)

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
