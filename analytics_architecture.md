# Analytics Viewer — Architecture & Network Analysis

## How It Works Today

The `analytics_viewer.py` is a **standalone, local-only Flask app** that:

1. Starts a web server on `127.0.0.1:8090` (localhost only)
2. Scans the **local filesystem** at `C:/ShareData` for `ProdLog_*.csv` files
3. Parses the folder structure to build a file tree: `Process → Model → Month → Files`
4. When a user picks a file, it runs `AnalyticsEngine.analyze_file()` on that CSV
5. Displays charts/KPIs in the browser

```mermaid
graph LR
    subgraph "Edge PC (Factory Floor)"
        PLC["PLC / Robot"] -->|TCP| SRV["server.py :4097"]
        SRV -->|writes| CSV["C:/ShareData/<br/>ProdLog_*.csv"]
        CSV -->|reads| AV["analytics_viewer.py :8090"]
        CSV -->|reads| DAPI["data_api.py :5000"]
    end
    
    subgraph "Office PC"
        OFFICE["🖥️ Office User"] -.->|❌ Cannot reach| AV
        OFFICE -.->|❌ Cannot reach| CSV
    end
    
    style OFFICE fill:#ff6b6b,color:#fff
```

> [!IMPORTANT]
> **The analytics_viewer reads files from the local disk.** It has **zero network capability** to fetch data from a remote machine. Running it on your office PC means it would scan `C:/ShareData` on *your office PC* — which has no data.

---

## The 4-Component Architecture (Current)

| Component | Runs On | Port | Role |
|---|---|---|---|
| `server.py` | Edge PC | 4097 | TCP socket — receives PLC data, writes CSV |
| `data_api.py` | Edge PC | 5000 | HTTP sidecar — exposes today's KPIs as JSON |
| `global_dashboard.py` | Office PC | 8080 | Polls `data_api.py` over network for **live** status |
| `analytics_viewer.py` | Edge PC | 8090 | **Local only** — reads CSV from local disk for **historical** analysis |

### What Already Works Over Network

✅ **`global_dashboard.py`** — already designed for remote use. It polls the `data_api.py` sidecar on each Edge PC via HTTP (configured in `settings.yaml` → `AGENTS`). You can run this from the office today.

### What Does NOT Work Over Network

❌ **`analytics_viewer.py`** — reads `C:/ShareData` locally. No remote file access. Cannot work from the office without changes.

---

## Your Constraints (Summarized)

| # | Constraint | Impact |
|---|---|---|
| 1 | Want to run viewer from office | Viewer must access Edge PC data remotely |
| 2 | No mirrored/synced database | Data stays only on Edge PC |
| 3 | No SMB share (security concern) | Cannot map `\\EdgePC\ShareData` as network drive |

---

## Solution Options

### Option A: Extend `data_api.py` with Historical Endpoints (⭐ Recommended)

The `data_api.py` sidecar already runs on each Edge PC and is already network-accessible. We add historical file-browsing and analysis endpoints to it, then make `analytics_viewer.py` call those endpoints instead of reading local files.

```mermaid
graph LR
    subgraph "Edge PC"
        CSV["C:/ShareData"] -->|reads| DAPI["data_api.py :5000"]
    end
    
    subgraph "Office PC"
        AV["analytics_viewer.py :8090"] -->|HTTP API| DAPI
        USER["🖥️ Office User"] --> AV
    end
    
    style USER fill:#51cf66,color:#fff
    style AV fill:#339af0,color:#fff
```

**What changes:**
- `data_api.py` gets 2 new endpoints: `/api/files` (list CSVs) and `/api/analyze?path=...` (analyze a specific file)
- `analytics_viewer.py` gets a `--remote http://edge-pc:5000` mode that calls `data_api` instead of reading local files
- Security: Add API key authentication to `data_api.py`

**Pros:**
- Minimal changes — reuses existing infrastructure
- Data never leaves Edge PC (no sync/mirror)
- Secure — HTTPS + API key, no open file shares
- Works over VPN or direct network

**Cons:**
- Requires `data_api.py` to be running on Edge PC
- Large CSV analysis happens on Edge PC (usually fine — they're small files)

---

### Option B: SSH Tunnel + Local Viewer

Create an SSH tunnel from office to Edge PC, forwarding the viewer port.

```
Office PC → SSH Tunnel → Edge PC:8090 (analytics_viewer)
```

**Pros:** Zero code changes
**Cons:** Requires SSH server on Edge PC, tunnel management, user must understand SSH

---

### Option C: Periodic Data Sync via Secure Transfer (SFTP/SCP)

A scheduled task on Edge PC pushes CSV files to office via SFTP.

**Pros:** Viewer works offline on office
**Cons:** Violates your "no mirrored data" constraint, stale data, extra storage

---

## Recommendation

**Option A** is the cleanest path. It:
- Keeps data on the Edge PC (no duplication)
- Uses the existing `data_api.py` (already deployed and tested)
- Adds proper authentication (no open shares)
- Lets you run `analytics_viewer.py` from the office with a single flag change

### Estimated Effort

| Task | Effort |
|---|---|
| Add `/api/files` + `/api/analyze` to `data_api.py` | ~30 min |
| Add `--remote` mode to `analytics_viewer.py` | ~30 min |
| Add API key auth to `data_api.py` | ~20 min |
| Tests | ~30 min |
| **Total** | **~2 hours** |

---

> [!NOTE]
> The `global_dashboard.py` already works this way — it polls remote `data_api.py` instances over HTTP. Option A simply extends this same pattern to historical data.
