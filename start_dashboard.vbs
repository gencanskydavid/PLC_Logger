Set WshShell = CreateObject("WScript.Shell")
' Run dashboard_app.py using pythonw (headless Python)
' The "0" at the end tells it to run hidden
WshShell.Run "pythonw admin/dashboard_app.py", 0
Set WshShell = Nothing
