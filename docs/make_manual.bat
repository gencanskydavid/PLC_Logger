@echo off
rem Regenerates PLC_Logger_User_Manual.pdf (project root) from docs\user_manual.html using Microsoft Edge.
rem Run after editing user_manual.html, before "python setup.py build".

set "EDGE=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" set "EDGE=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" (
    echo Microsoft Edge not found.
    exit /b 1
)

"%EDGE%" --headless --disable-gpu --no-pdf-header-footer --user-data-dir="%TEMP%\plclogger_manual_edge" ^
    --print-to-pdf="%~dp0..\PLC_Logger_User_Manual.pdf" "file:///%~dp0user_manual.html"
if errorlevel 1 exit /b 1
echo Written: %~dp0..\PLC_Logger_User_Manual.pdf
