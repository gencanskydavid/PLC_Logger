# Project Architecture - PLC Logger

This document outlines the software architecture and module relationships within the PLC Logger project.

## 📁 Module Structure

### 1. `modules/core/`
The foundation of the application.
- `settings.py`: Centralized configuration management with robust path resolution.
- `utils.py`: Low-level binary data conversion and common utility functions.

### 2. `modules/analytics/`
Data processing and metric generation.
- `AnalyticsEngine`: A Pandas-based class that parses CSV logs to calculate KPIs like efficiency and recurring error patterns.

### 3. `modules/logger/`
Event ingestion and file persistence.
- `Info`: Translates raw PLC bytes into structured metadata.
- `Logger`: Handles high-concurrency file writes to a daily-rotated CSV structure.

### 4. `modules/notifier.py`
Alerting and automated reporting.
- Converts analytics data into HTML email summaries for administrative review.

## 🔄 Data Flow

```mermaid
graph TD
    PLC[PLC/Robot Agent] -->|TCP Bytes| TS[ThreadedServer]
    TS -->|Raw Data| Info[Info Parser]
    Info -->|CS| Log[Logger]
    Log -->|Write| CSV[(Daily CSV Logs)]
    CSV -->|Read| AE[AnalyticsEngine]
    AE -->|API JSON| Dashboard[Flask Dashboard]
    AE -->|HTML| Email[SMTP Email Report]
```

## 🛠️ Key Components

### `ThreadedServer` (server.py)
Handles two roles:
1.  **TCP Ingester**: A high-performance socket server for incoming machine events.
2.  **Status Source**: Serves minimal JSON status data for the dashboard poller.

### `Dashboard Application` (admin/dashboard_app.py)
A Flask-powered UI that periodically polls all configured agents. It caches data in memory (`agent_data_store`) to ensure the frontend remains performant without stressing the machine agents.

### `AnalyticsEngine` (modules/analytics/__init__.py)
Encapsulates all logic for reading production logs and producing actionable insights, including production efficiency and hourly trends.

---
*Documentation updated: March 2026*
