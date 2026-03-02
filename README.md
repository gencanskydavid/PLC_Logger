# PLC Logger & Dashboard

A professional, real-time monitoring and analytics solution for PLC (Programmable Logic Controller) and Robot agents. 

## 🚀 Quick Start (5 minutes)

1.  **Configure**: Update `settings.yaml` with your PLC IP addresses and event codes.
2.  **Start Server**: Run the central logger server to begin data ingestion.
    ```bash
    python server.py
    ```
3.  **Launch Dashboard**: Start the Flask dashboard to visualize live machine data.
    ```bash
    python admin/dashboard_app.py
    ```
4.  **View**: Access the dashboard at `http://127.0.0.1:5000`.

## ✨ Key Features

-   **Real-time Analytics**: Tracks production efficiency and error rates with sub-second latency.
-   **Multi-Machine Support**: Scalable architecture that polls multiple agents concurrently.
-   **Modern Dashboard**: Glassmorphism UI with dark mode, responsive on desktop and mobile.
-   **Automated Reporting**: Generates daily HTML reports sent via email.
-   **Historical Baseline**: Compares current performance against 30-day historical benchmarks.
-   **Dynamic Discovery**: Agents are automatically detected from `settings.yaml`.

## ⚙️ Configuration

The system is primarily configured via `settings.yaml` in the root directory. Key settings include:

| Setting | Description |
| :--- | :--- |
| `AGENTS` | List of machine IDs, friendly names, and status URLs. |
| `DEVICE` | The protocol/type of the PLC (e.g., `robot`, `plc_omron`). |
| `NOTIFICATIONS_ENABLED` | Set to `True` for automated email reports. |
| `*_TEXT_DIC` | Mappings for translating raw event/model IDs into human-readable text. |

## 🏗️ Technical Stack

-   **Backend**: Python 3.10+, Flask, Pandas, SMTP.
-   **Frontend**: HTML5, Vanilla CSS (Glassmorphism), Vanilla JS (Fetch API).
-   **Ingestion**: Multi-threaded TCP Socket Server.

---
*Maintained by the Antigravity Kit for PLC Monitoring.*
