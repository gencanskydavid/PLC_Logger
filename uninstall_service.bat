@echo off
rem Stops and removes the PLC Logger service. Run as Administrator from the build folder.

net session >nul 2>&1
if errorlevel 1 (
    echo This script must be run as Administrator.
    pause
    exit /b 1
)
cd /d "%~dp0"

sc stop PLCLogger
PLCLoggerService.exe remove
netsh advfirewall firewall delete rule name="PLC_Logger"
reg delete "HKLM\Software\Microsoft\Windows\CurrentVersion\Run" /v PLCLoggerMonitor /f
taskkill /im PLCLoggerMonitor.exe /f >nul 2>&1

echo.
echo PLC Logger service removed.
pause
