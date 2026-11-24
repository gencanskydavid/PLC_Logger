"""
PLC Logger as a Windows service (built as PLCLoggerService.exe).

Install with install_service.bat (as Administrator); it also sets auto start
and restart on failure. Manual commands (as Administrator):
    PLCLoggerService.exe --startup auto install
    PLCLoggerService.exe start | stop | remove
For console debugging run server.exe (or python server.py) instead.
"""
import logging
import os
import sys
import threading

import servicemanager
import win32api
import win32service
import win32serviceutil

CTRL_LOGOFF_EVENT = 5


class PLCLoggerService(win32serviceutil.ServiceFramework):
    _svc_name_ = "PLCLogger"
    _svc_display_name_ = "PLC Logger"
    _svc_description_ = "Receives production events from PLCs over TCP and writes them to CSV logs."

    def __init__(self, args):
        super().__init__(args)
        self.stop_event = threading.Event()

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        self.stop_event.set()

    # Defining SvcShutdown makes the service accept the system shutdown notification
    SvcShutdown = SvcStop

    def SvcDoRun(self):
        # User logoff must not terminate the service process
        win32api.SetConsoleCtrlHandler(lambda ctrl_type: ctrl_type == CTRL_LOGOFF_EVENT, True)
        try:
            import server  # loads settings.yaml; imported here so config errors reach the Event Log
            server.setup_logging()
            server.run(self.stop_event)
        except Exception as e:
            if self.stop_event.is_set():
                return  # error caused by stopping (socket closed early): a normal stop, not a crash
            logging.exception("Service failed")
            logging.shutdown()
            servicemanager.LogErrorMsg(f"PLC Logger service failed: {e!r}")
            # Exit without reporting STOPPED: the SCM sees a crash and its recovery actions restart the service
            os._exit(1)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        # Started by the Service Control Manager
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(PLCLoggerService)
        servicemanager.StartServiceCtrlDispatcher()
    else:
        # Exit code lets install_service.bat detect failures
        sys.exit(win32serviceutil.HandleCommandLine(PLCLoggerService))
