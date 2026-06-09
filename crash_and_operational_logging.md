# PLC Logger Suite — Crash & Operational Logging Guide

When compiling applications into standalone Windows `.exe` files using **cx_Freeze** and `base="Win32GUI"`, **Windows completely discards the console window and all `stdout` / `stderr` output.** 

Without proper logging, if a background application crashes (e.g. port is already in use, or `settings.yaml` is corrupted), it will silently exit with **zero visible error messages or feedback.**

To prevent this, a highly robust, unified logging and crash capture system has been integrated into all four modules.

---

## 🏛️ How It Works (The Safe Net)

Every module now integrates `modules.logging_setup.setup_logging()`. On startup, this utility does three critical things:

```mermaid
flowchart TD
    App[Compiled Win32GUI Executable] --> Setup[logging_setup.py]
    Setup --> H1[1. Global sys.excepthook registered]
    Setup --> H2[2. sys.stderr redirected to logger]
    Setup --> H3[3. Persistent file handler connected]
    
    H1 --> LogFile[(sys_log/App_Name.log)]
    H2 --> LogFile
    H3 --> LogFile
```

1. **Uncaught Exception Hook:** Intercepts any uncaught exception (even outside standard `try-except` blocks) on the main thread and writes a complete stack traceback into the persistent log file before the application exits.
2. **Standard Error Redirection:** Captures all generic stderr outputs (such as library load warnings, socket drop notifications, and Flask web transaction traces) and routes them into the logging facility.
3. **Headless Logging:** Resolves absolute directory paths correctly whether running in source development mode or compiled inside frozen executables.

---

## 📂 Where to Find Log Files

All logs are stored inside the `sys_log/` directory, located in the **same folder** as your compiled `.exe` files:

```
[your_deployment_folder]/
├── Logger.exe
├── DataAPI.exe
├── GlobalDashboard.exe
├── AnalyticsViewer.exe
├── settings.yaml
└── sys_log/
    ├── server.log               # Logger.exe operational logs (socket bindings, client joins)
    ├── data_api.log             # DataAPI.exe HTTP routing & file analysis logs
    ├── global_dashboard.log     # GlobalDashboard.exe background polling worker logs
    ├── analytics_viewer.log     # AnalyticsViewer.exe browser connection & remote proxy logs
    └── [yymmdd].log             # Daily detailed PLC transaction telemetry (from server.py)
```

---

## 🕵️ Troubleshooting Common Startup Scenarios

If an executable starts and immediately exits, open the corresponding `.log` file in the `sys_log/` directory. Here is what to look for:

### Scenario 1: Port is Already in Use
**Symptom:** `Logger.exe` or `DataAPI.exe` fails to boot.
**Log Output (`sys_log/server.log`):**
```text
2026-05-18 10:00:00,105 [CRITICAL] (MainThread) Uncaught Exception occurred in application:
Traceback (most recent call last):
  File "server.py", line 120, in <module>
    server = ThreadedServer(HOST, settings.PORT)
  File "server.py", line 22, in __init__
    self.ServerSocket.bind((self.host, self.port))
OSError: [Errno 98] Address already in use
```
* **Resolution:** Another instance is running, or a different application is occupying the port. Use `netstat -ano | findstr [PORT]` to locate and terminate the process.

### Scenario 2: Corrupted or Missing `settings.yaml`
**Symptom:** Application exits instantly on double-click.
**Log Output (`sys_log/data_api.log`):**
```text
2026-05-18 10:05:00,004 [CRITICAL] (MainThread) Uncaught Exception occurred in application:
Traceback (most recent call last):
  File "modules/settings.py", line 12, in <module>
    config = yaml.safe_load(stream)
yaml.parser.ParserError: while parsing a block mapping ... expected <block end>, but found '<block mapping start>'
```
* **Resolution:** Validate that your `settings.yaml` file is in the same directory as the `.exe` and is properly structured.

### Scenario 3: Remote Network Timeout
**Symptom:** Office dashboard shows machine as `offline`.
**Log Output (`sys_log/global_dashboard.log`):**
```text
2026-05-18 10:10:12,410 [WARNING] (MainThread) Poll failed for unit1: HTTPConnectionPool(host='192.168.1.100', port=5000): Max retries exceeded with url: /api/status (Connection timed out)
```
* **Resolution:** The Edge PC is shut down, the `DataAPI.exe` is not running, or firewalls are blocking port `5000` on the factory network.

---

> [!TIP]
> Keep `sys_log/` open in a file explorer during initial deployment. If an application disappears without raising a Windows error popup, the **exact traceback** is guaranteed to be recorded inside `sys_log/`.
