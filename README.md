# PLC Logger

A TCP server that receives production events from PLCs and robots on the line
and writes them to daily CSV files under `C:\ShareData`. In production it runs as a
Windows service: it starts at boot without anyone logging on, has no window to close,
standard (non-admin) users cannot stop it, and Windows restarts it if it crashes or is killed.

> **User manual** for operators, administrators and maintenance: `PLC_Logger_User_Manual.pdf`
> (also in the build folder). Source: `docs/user_manual.html`; after editing it run `docs\make_manual.bat`.
> `PLC_Logger_manual.pdf` describes the old way of starting the script from cmd.

## How it works

```
PLC / robot ──TCP──> PLCLoggerService.exe (server.py)
                      │  parse message (DEVICE)  →  reply OK / ERROR
                      ▼
                     modules/logger.py
                      ├─> C:\ShareData\...\ProdLog_<YYMMDD>.csv     production data
                      ├─> sys_log\pending.txt                         only while a CSV is locked
                      └─> sys_log\live_<YYMMDD>.log ──> PLCLoggerMonitor.exe (operator window)
```

1. Each PLC/robot connects to the server and sends one message per event: four values
   `data, process, event, model`.
2. The server looks up the names in `settings.yaml` and builds one CSV line.
3. The line is appended to the CSV file for that process, model and day.
4. Events listed in `EVENT_PRINT_LIST` (E03 errors) also go to the operator monitor.
5. The PLC gets a reply only after the line is stored.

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
| `setup.py` | cx_Freeze build script |
| `Spec.xlsx` | Logger specification: event numbers, codes, meaning of the data value |
| `PLC_Logger_User_Manual.pdf`, `docs/` | User manual and its HTML source + `make_manual.bat` |

## Configuration (`settings.yaml`)

- `DEVICE`: `robot` (Denso, ASCII `data,process,event,model\r`), `plc_omron` (4 bytes),
  anything else = Panasonic/Mitsubishi (4 little-endian 16-bit words).
- `PORT`: TCP port as a number.
- `PROCESS_TEXT_DIC`, `MODEL_TEXT_DIC`: names used in the CSV folder path and texts.
- `EVENT_CODE_DIC`, `EVENT_TEXT_DIC`: events not listed here are rejected (reply `ERROR`).
- `EVENT_PRINT_LIST`: event codes shown to the operator (console and monitor window).

`settings.yaml` is read at start. Restart the service after you change it.

## Message protocol

Every message carries four values, in this order:

| # | Value | Meaning |
|---|---|---|
| 0 | data | Depends on the event: error number (E03), model number (B0), 1 = Auto / 2 = Manual (B1), ... see `Spec.xlsx` |
| 1 | process | Process (unit) number, key of `PROCESS_TEXT_DIC` |
| 2 | event | Event number, key of `EVENT_CODE_DIC` / `EVENT_TEXT_DIC` |
| 3 | model | Model number, key of `MODEL_TEXT_DIC` |

| `DEVICE` | Message | Reply when stored |
|---|---|---|
| `robot` | ASCII `data,process,event,model\r` | `OK\r` |
| `plc_omron` | 4 bytes, one per value | 6 bytes `7B 00 00 00 00 00` (123, little-endian) |
| other | 4 × 16-bit words, little-endian (8 bytes) | 6 bytes `7B 00 00 00 00 00` |

The reply is `ERROR` when the message is not stored. Causes:
- the event number is not in `EVENT_CODE_DIC` / `EVENT_TEXT_DIC`;
- a value is not a number;
- for E03, the error number is missing from the error file, or appears in it twice;
- the CSV cannot be written.

The cause is in `sys_log\app.log`. An unknown process or model number is still logged, as
`Process <n>` / `Model <n>`.

## CSV output

One file per process, model and day:
`C:\ShareData\Process<n>\EasyProgram\Production inf\<model text>\ProdLog\<YYMM>\ProdLog_<YYMMDD>.csv`.
The files are UTF-16 and have no header row. Each line is
`YY/MM/DD HH:MM:SS,<event code>,<event text>` plus extra columns for some events:

| Event code | Extra columns | Example |
|---|---|---|
| E03 | `,<error text>,1` | `26/11/24 08:15:02,E03,Increment arbitrary counter,Glue missing,1` |
| B1 | `,Auto` (data = 1) or `,Manual` | `26/11/24 08:00:00,B1,Operation mode change,Auto` |
| B0, D06, D16 | `,<data>` | `26/11/24 08:01:10,D06,1cycle operation is completed,42` |
| others | none | `26/11/24 06:00:00,A0,Mass Production Start` |

## Error texts for E03 (`Errors/error_p<n>.csv`)

Each process has one file, named after its process number (`error_p1.csv` for process 1).
- **Format:** CSV in UTF-8; the "CSV UTF-8" format from Excel works.
- **Columns:** the first column is the error number (the data value sent with E03) and the
  second is the text written to the CSV and shown in the monitor. Other columns are ignored.
- **Header rows:** rows whose first column is not a number, such as a header, are skipped.
- **Duplicates:** each error number may appear only once in a file.
- **Changes:** the file is read for every E03 event, so a change takes effect immediately,
  without a restart.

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

## Development and debugging

Run from source with Python 3.12:

```
pip install pyyaml pywin32 cx_Freeze
python server.py
```

When run from source, the program folder is the project root. `settings.yaml`, `Errors\` and
`sys_log\` are used from there, and the CSV files still go to `C:\ShareData`.

On a PC where the service runs, stop the service first, then run `server.exe` (or
`python server.py`) in a console. Ctrl+C stops it cleanly.

`python client.py` sends a test message every 5 s to `127.0.0.1:4097`:
- The port is fixed in the script, not read from `settings.yaml`.
- Set `input_string` in the script to values that exist in `settings.yaml`. Otherwise the
  reply is `ERROR`; the default `12 34 56 78` uses event 56, which is not defined.

Only Windows is supported for production. On macOS, the logger writes to a developer path
that is fixed in `modules/logger.py`. On other systems it exits.

## Known limitations

- Each TCP `recv()` is treated as one message. Messages that TCP joins together or splits are
  not separated or rejoined. This needs the exact frame sizes from the PLC programs.
- A client connection that is idle for more than 10 s is closed by the server.
