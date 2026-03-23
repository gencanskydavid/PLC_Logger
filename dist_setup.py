import sys
from cx_Freeze import setup, Executable
import os

# Dependencies are automatically detected, but some might need help
build_exe_options = {
    "packages": ["os", "sys", "pandas", "yaml", "requests", "json", "threading", "logging", "socket", "time", "datetime", "smtplib", "email", "glob", "pathlib", "flask", "flask_cors"],
    "includes": ["modules.core.settings", "modules.core.utils", "modules.logger", "modules.analytics", "modules.notifier"],
    "include_files": ["settings.yaml", "modules/", "admin/templates/"], # Include config, modules, and templates
}

# Base for GUI applications (None for console apps)
# Using "Win32GUI" prevents a console window from popping up when the .exe is run
base = "Win32GUI" if sys.platform == "win32" else None

setup(
    name="PLC_Logger_System",
    version="2.2",
    description="PLC Logger Federated System (Server, Client, and Web Global Dashboard)",
    options={"build_exe": build_exe_options},
    executables=[
        Executable("server.py", base=base, target_name="PLC_Server.exe"),
        Executable("client.py", base=base, target_name="PLC_Client.exe"),
        Executable("admin/dashboard_app.py", base=base, target_name="PLC_Web_Dashboard.exe"),
    ],
)

# How to use:
# 1. Install cx_Freeze: pip install cx_Freeze
# 2. Run this script: python dist_setup.py build
