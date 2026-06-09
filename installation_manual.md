# PLC Logger Suite — Installation & Deployment Manual

This guide describes how to build, deploy, and configure the distributed **4-Component PLC Logger Suite**.

---

## 🏛️ System Overview

The system consists of four lightweight components compiled into standalone Windows executables (`.exe`):

```mermaid
graph TD
    subgraph "Edge PC (Factory Floor)"
        PLC["🤖 PLC / Robot"] -->|TCP Socket| LOG["💾 Logger.exe (:4097)"]
        LOG -->|Writes CSVs| DATA["C:/ShareData/"]
        API["📡 DataAPI.exe (:5000)"] -->|Reads Logs| DATA
    end

    subgraph "Office / Central PC"
        DASH["📊 GlobalDashboard.exe (:8080)"] -->|Polls Live status| API
        VIEW["📈 AnalyticsViewer.exe (:8090)"] -->|HTTP Remote Analysis| API
    end
```

| Component | Target Name | Executed On | Primary Port | Function |
| :--- | :--- | :--- | :--- | :--- |
| `server.py` | `Logger.exe` | **Edge PC** | `4097` (TCP) | Listens for binary packets from PLCs, parses, writes logs to disk |
| `data_api.py` | `DataAPI.exe` | **Edge PC** | `5000` (HTTP) | Provides live KPIs, directory listing, and remote log analysis |
| `global_dashboard.py`| `GlobalDashboard.exe`| **Office PC** | `8080` (HTTP) | Aggregates and displays live statuses of all Edge PCs |
| `analytics_viewer.py`| `AnalyticsViewer.exe`| **Office PC** | `8090` (HTTP) | Offline/remote explorer for historical log analysis |

---

## 🛠️ Step 1: Compilation (Build standalone `.exe`)

To compile the Python source code into independent Windows executables without requiring a Python installation on production machines:

1. Open PowerShell or Command Prompt at the project root.
2. Install compilation dependencies:
   ```cmd
   pip install cx_Freeze pandas flask flask-cors requests pyyaml
   ```
3. Build the executables:
   ```cmd
   python setup.py build
   ```
4. Find your compiled binaries inside the `build/exe.win-amd64-3.12/` (or similar depending on your Python version) directory.

---

## 📡 Step 2: Deployment on Edge PC(s)

Copy the compiled build folder contents to each factory Edge PC (e.g. into `C:\PLC_Logger\`).

### 1. Configure the Logger & TCP Port
Open `settings.yaml` on the Edge PC and configure:
* **DEVICE**: `"plc_omron"` (Denso `"robot"`, or `"panasonic_plc"`)
* **PORT**: `4097` (port where your PLCs send data)

### 2. Configure Security & Remote Access
To secure historical log analysis and live KPI queries over the network, generate a secure API token:
1. Generate a token:
   ```cmd
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
2. Paste the token in `settings.yaml` on the Edge PC:
   ```yaml
   DATA_API_KEY: "your_generated_secure_token_here"
   ```

### 3. Setup Automatic Windows Startup
To ensure logging starts automatically whenever the Edge PC reboots:
1. Run [install_startup.bat](file:///c:/Users/alcz11702216/Documents/GitHub/PLC_Logger/install_startup.bat) on the Edge PC.
2. This creates registry/folder shortcuts in the Windows Startup folder for `Logger.exe` and `DataAPI.exe`.

---

## 🖥️ Step 3: Deployment in the Office

To view statuses and analyze historical logs remotely from your office PC:

### 1. Configure Live Dashboard
Open `settings.yaml` on your office PC and list the Edge PCs you want to monitor:
```yaml
AGENTS:
  - id: "unit1"
    name: "Unit 1 - Glue"
    url: "http://192.168.1.100:5000/api/status" # Replace with Edge PC IP
  - id: "unit2"
    name: "Unit  unit2"
    url: "http://192.168.1.101:5000/api/status"
```
Launch the Live Dashboard:
```cmd
GlobalDashboard.exe
```
Open your browser to `http://127.0.0.1:8080`.

### 2. Launch Historical Analytics Viewer (Remote Mode)
To search and parse files residing on the Edge PC without duplicating them or configuring open SMB network shares, launch the viewer using the `--remote` flag:
```cmd
AnalyticsViewer.exe --remote http://192.168.1.100:5000 --api-key your_generated_secure_token_here
```
Open your browser to `http://127.0.0.1:8090`. All operations (file navigation, KPI calculations, and Pareto charting) are run over secure HTTP queries.

---

## 🧪 Verification & Testing
Before moving the setup into production, run the diagnostic suite:
```cmd
python run_suite.py
```
This tests all 4 applications, database merging logic, security authentication filters, and network routing proxy rules. All logs and results will be stored in `test_report.log`.
