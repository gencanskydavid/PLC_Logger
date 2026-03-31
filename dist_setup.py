import sys
from cx_Freeze import setup, Executable
import os

# Dependencies are automatically detected, but some might need help
build_exe_options = {
    "packages": ["os", "sys", "pandas", "numpy", "yaml", "requests", "json", "threading", "logging", "socket", "time", "datetime", "smtplib", "email", "glob", "pathlib", "flask", "flask_cors", "http.server"],
    "includes": ["modules.core.settings", "modules.core.utils", "modules.logger", "modules.analytics", "modules.notifier"],
    "include_files": [
        ("settings.yaml", "settings.yaml"),
        ("modules/", "modules/"),
        ("admin/templates/", "templates/")
    ],
    "zip_exclude_packages": ["numpy", "pandas"],
    "include_msvcr": True,
    "excludes": ["_vendor_lib", "tkinter", "unittest"],
    "bin_excludes": ["libcrypto-1_1.dll", "libssl-1_1.dll"] # Avoid potential SSL conflicts
}

# Base for GUI applications (None for console apps)
# Using "Win32GUI" prevents a console window from popping up when the .exe is run
server_base = "Win32GUI" if sys.platform == "win32" else None
dashboard_base = "Win32GUI" if sys.platform == "win32" else None

setup(
    name="PLC_Logger_System",
    version="2.2",
    description="PLC Logger Federated System (Server and Web Global Dashboard)",
    options={"build_exe": build_exe_options},
    executables=[
        Executable("server.py", base=server_base, target_name="PLC_Server.exe"),
        #Executable("client.py", base=None, target_name="PLC_Client.exe"),
        Executable("admin/dashboard_app.py", base=dashboard_base, target_name="PLC_Web_Dashboard.exe"),
    ],
)

# How to use:
# 1. Install cx_Freeze: pip install cx_Freeze
# 2. Run this script: python dist_setup.py build
