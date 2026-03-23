Set WshShell = CreateObject("WScript.Shell")
' Run server.py using pythonw (headless Python)
' The "0" at the end tells it to run hidden
WshShell.Run "pythonw server.py", 0
Set WshShell = Nothing
