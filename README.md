# PLC Logger

A TCP server that receives production events from PLCs and robots on the line
and writes them to daily CSV files under `C:\ShareData`. In production it runs as a
Windows service: it starts at boot without anyone logging on, has no window to close,
standard (non-admin) users cannot stop it, and Windows restarts it if it crashes or is killed.

> **User manual** for operators, administrators and maintenance: `PLC_Logger_User_Manual.pdf`
> (also in the build folder). Source: `docs/user_manual.html`; after editing it run `docs\make_manual.bat`.
> `PLC_Logger_manual.pdf` describes the old way of starting the script from cmd.

## Files

| File | Purpose |
|---|---|
| `server.py` | TCP server: receives messages, sends replies. Run directly for a console session (debugging). |
| `service.py` | Windows service wrapper (pywin32) → `PLCLoggerService.exe` |
| `monitor.py` | Operator console → `PLCLoggerMonitor.exe`: live messages + warning when the service is not running |
| `modules/logger.py` | Parses events, writes CSV lines, pending spool, live messages |
| `modules/settings.py` | Loads `settings.yaml` |
| `modules/utils.py` | Data parsing helpers, program folder (`app_dir()`) |
| `settings.yaml` | Device type, port, process/model/event dictionaries |
| `Errors/error_p<n>.csv` | Error texts for event E03, one file per process number |
| `install_service.bat` / `uninstall_service.bat` | Service install/removal (run as Administrator) |
| `client.py` | Test client that sends a sample message every 5 s |

## Configuration (`settings.yaml`)

- `DEVICE`: `robot` (Denso, ASCII `data,process,event,model\r`), `plc_omron` (4 bytes),
  anything else = Panasonic/Mitsubishi (4 little-endian 16-bit words).
- `PORT`: TCP port as a number.
- `PROCESS_TEXT_DIC`, `MODEL_TEXT_DIC`: names used in the CSV folder path and texts.
- `EVENT_CODE_DIC`, `EVENT_TEXT_DIC`: events not listed here are rejected (reply `ERROR`).
- `EVENT_PRINT_LIST`: event codes shown to the operator (console and monitor window).

`settings.yaml` is read at start. Restart the service after you change it.

## Build

Requirements: Python 3.12 with `cx_Freeze`, `pyyaml`, `pywin32`. The build is about 22 MB.

```
python setup.py build
```

The output is in `build\exe.win-amd64-3.12\`.

## Install as a service

1. Copy the build folder to the line PC, preferably to `C:\Program Files\PLC_Logger`.
2. Right-click `install_service.bat` → **Run as administrator**. The script:
   - registers the `PLCLogger` service: automatic start, runs as LocalSystem
   - sets recovery to restart after 5 s, 5 s, then every 30 s (also after a non-crash error exit)
   - sets folder permissions: Administrators/SYSTEM full control, Users read only. The service
     runs as SYSTEM, so users must not be able to replace its files.
   - adds the firewall rule `PLC_Logger` for `PLCLoggerService.exe`. This replaces section A of the PDF manual.
   - starts `PLCLoggerMonitor.exe` at every user logon
   - starts the service

   You can run the script again, for example after an update.

To update: run `uninstall_service.bat` as administrator, replace the files, then run `install_service.bat` again.

Useful commands (as Administrator):

```
sc query PLCLogger          state
sc stop PLCLogger           stop (recovery does not restart a stop you request)
sc start PLCLogger          start
```

## Operator monitor

`PLCLoggerMonitor.exe` opens at logon and shows:
- events from `EVENT_PRINT_LIST` (e.g. E03 errors): all of today's on start, then new ones as they arrive
- `[WARNING] PLC Logger service is NOT running` if the service is stopped
- `[WARNING] PLC Logger cannot open port ...` if the port is taken by another program

Closing the window does not stop logging.

## Where to look

| What | Where |
|---|---|
| Production data | `C:\ShareData\Process<n>\EasyProgram\Production inf\<model>\ProdLog\<YYMM>\ProdLog_<YYMMDD>.csv` (UTF-16) |
| System log | `sys_log\app.log` in the program folder (rotated at midnight, 90 days kept) |
| Operator messages | `sys_log\live_<YYMMDD>.log` |
| Lines waiting for a locked CSV | `sys_log\pending.txt` |
| Service start/crash errors | Event Viewer → Windows Logs → Application, source `PLCLogger` |

## Behaviour worth knowing

- **CSV open in Excel:** the write is retried for about 1.5 s. If the file is still locked, the line
  is kept in `sys_log\pending.txt` and the PLC still gets the OK reply. The next event that is
  logged writes all pending lines to their CSV files in the original order, once the files are
  free. Close the CSV in Excel, or open a copy, so the data is not delayed.
- **Port in use / second instance:** only one program can listen on the port. If another program
  already uses it, the service keeps retrying (up to every 60 s) and the monitor shows a warning.
  To debug with `server.exe` on a PC where the service runs, stop the service first.
- **User logoff** does not affect the service.

## Debugging

Stop the service and run `server.exe` (or `python server.py`) in a console. Ctrl+C stops it
cleanly. `python client.py` sends test messages to `127.0.0.1:4097`.

## Known limitations

- Each TCP `recv()` is treated as one message. Messages that TCP joins together or splits are
  not separated or rejoined. This needs the exact frame sizes from the PLC programs.
- A client connection that is idle for more than 10 s is closed by the server.
