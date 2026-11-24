@echo off
rem Installs PLC Logger as a Windows service. Run as Administrator from the build folder.
rem  - Automatic start at boot (no user logon needed), runs as LocalSystem
rem    -> standard users cannot stop it or end it in Task Manager
rem  - Restarted automatically after a crash or kill
rem  - Firewall rule for the service exe
rem  - Monitor window (live messages) starts at every user logon
rem  - Folder permissions: only Administrators/SYSTEM can change files, Users read only
rem    (the service runs as SYSTEM, so a user-writable folder would let users replace its code)
rem Recommended location: C:\Program Files\PLC_Logger

net session >nul 2>&1
if errorlevel 1 (
    echo This script must be run as Administrator.
    pause
    exit /b 1
)
cd /d "%~dp0"

rem SIDs instead of group names, so it works on localized (e.g. Czech) Windows:
rem S-1-5-18 SYSTEM, S-1-5-32-544 Administrators, S-1-5-32-545 Users
icacls "%~dp0." /inheritance:r /grant:r *S-1-5-18:(OI)(CI)F *S-1-5-32-544:(OI)(CI)F *S-1-5-32-545:(OI)(CI)RX
if errorlevel 1 goto :failed
icacls "%~dp0*" /reset /T /Q
if errorlevel 1 goto :failed

PLCLoggerService.exe --startup auto install
if errorlevel 1 goto :failed

rem Restart after 5 s, 5 s, then every 30 s; failure counter resets after 1 day
sc failure PLCLogger reset= 86400 actions= restart/5000/restart/5000/restart/30000
rem Also apply recovery when the service stops with an error (not only on crash)
sc failureflag PLCLogger 1

netsh advfirewall firewall delete rule name="PLC_Logger" >nul 2>&1
netsh advfirewall firewall add rule name="PLC_Logger" dir=in action=allow program="%~dp0PLCLoggerService.exe" enable=yes

reg add "HKLM\Software\Microsoft\Windows\CurrentVersion\Run" /v PLCLoggerMonitor /t REG_SZ /d "\"%~dp0PLCLoggerMonitor.exe\"" /f

rem Start only if not already running (re-running this script is safe)
sc query PLCLogger | find "RUNNING" >nul
if errorlevel 1 (
    PLCLoggerService.exe --wait 30 start
    if errorlevel 1 goto :failed
)

echo.
echo PLC Logger service installed and started.
pause
exit /b 0

:failed
echo.
echo Installation failed, see messages above.
pause
exit /b 1
