# cx_Freeze build configuration
# Run from project root: python setup.py build
#
# Builds 4 independent executables:
#   Logger.exe           - Pure TCP ingester (server.py)
#   DataAPI.exe          - Edge sidecar JSON API (data_api.py)
#   GlobalDashboard.exe  - Central browser dashboard (global_dashboard.py)
#   AnalyticsViewer.exe  - Offline historical viewer (analytics_viewer.py)

from cx_Freeze import setup, Executable

# ── Shared options ───────────────────────────────────────────────────────────
COMMON_PACKAGES = [
    "sys", "os", "yaml", "pandas", "numpy",
    "flask", "flask_cors", "requests", "threading"
]
COMMON_EXCLUDES = ["tkinter"]

# Files required by all builds
BASE_FILES = [
    "settings.yaml",
    "Errors/",
    ("modules", "modules"),       # include entire modules folder
]

# Templates and static assets for the two web-UI applications
UI_FILES = BASE_FILES + [
    ("dashboard_templates", "dashboard_templates"),
]

# ── Per-executable options ───────────────────────────────────────────────────
logger_opts = {
    "packages":      COMMON_PACKAGES + ["socket"],
    "excludes":      COMMON_EXCLUDES + ["flask", "flask_cors", "requests"],
    "include_files": BASE_FILES,
}

data_api_opts = {
    "packages":      COMMON_PACKAGES + ["glob"],
    "excludes":      COMMON_EXCLUDES,
    "include_files": BASE_FILES,
}

global_dashboard_opts = {
    "packages":      COMMON_PACKAGES,
    "excludes":      COMMON_EXCLUDES,
    "include_files": UI_FILES,
}

analytics_viewer_opts = {
    "packages":      COMMON_PACKAGES + ["webbrowser", "glob"],
    "excludes":      COMMON_EXCLUDES,
    "include_files": UI_FILES,
}

# ── Setup ────────────────────────────────────────────────────────────────────
setup(
    name="PLC Logger Suite",
    version="3.0.0",
    options={
        "build_exe": {
            # cx_Freeze does not support per-executable options in multi-exe
            # mode directly, so we use the broadest common set here.
            "packages":      COMMON_PACKAGES + ["socket", "glob", "webbrowser"],
            "excludes":      COMMON_EXCLUDES,
            "include_files": UI_FILES,
        }
    },
    executables=[
        Executable("server.py",           target_name="Logger.exe",          base="Win32GUI"),
        Executable("data_api.py",         target_name="DataAPI.exe",          base="Win32GUI"),
        Executable("global_dashboard.py", target_name="GlobalDashboard.exe",  base="Win32GUI"),
        Executable("analytics_viewer.py", target_name="AnalyticsViewer.exe",  base="Win32GUI"),
    ]
)


