# Build (from the project root): python setup.py build
# Output: build/exe.win-amd64-3.12/ with server.exe, PLCLoggerService.exe, PLCLoggerMonitor.exe
# and the install/uninstall scripts. See README.md for deployment.

from cx_Freeze import setup, Executable


build_exe_options = {"packages": ["sys", "os", "yaml",
                                  "ctypes", "logging", "platform"],
                     # win32timezone is imported lazily by win32serviceutil
                     "includes": ["servicemanager", "win32service", "win32serviceutil",
                                  "win32event", "win32api", "win32timezone"],
                     "excludes": ["tkinter"],
                     # Ship vcruntime140*.dll: pywin32 .pyd files need VCRUNTIME140_1.dll,
                     # which line PCs without the VC++ Redistributable do not have
                     "include_msvcr": True,
                     "include_files": ["settings.yaml", "Errors/",
                                       "install_service.bat", "uninstall_service.bat",
                                       "PLC_Logger_User_Manual.pdf"]}  # regenerate: docs\make_manual.bat


setup(
    name="Logger v2.1.3",
    version="2.1.3",
    options={"build_exe": build_exe_options},
    executables=[Executable("server.py"),  # console version, for debugging
                 Executable("service.py", target_name="PLCLoggerService.exe"),
                 Executable("monitor.py", target_name="PLCLoggerMonitor.exe")]
)

