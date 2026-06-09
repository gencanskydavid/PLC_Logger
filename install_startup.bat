@echo off
setlocal

:: ==================================================
:: PLC Logger - Startup Installer
:: This script creates shortcuts for Logger and DataAPI
:: and places them in the Windows Startup folder.
:: ==================================================

echo [INFO] Preparing Startup shortcuts...

:: Define paths
set "STARTUP_FOLDER=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "LOGGER_EXE=%~dp0Logger.exe"
set "API_EXE=%~dp0DataAPI.exe"

:: Check if EXEs exist in the current folder
if not exist "%LOGGER_EXE%" (
    echo [ERROR] Logger.exe not found in this folder!
    echo Please run this script FROM the folder containing your built .exe files.
    pause
    exit /b
)

if not exist "%API_EXE%" (
    echo [ERROR] DataAPI.exe not found in this folder!
    pause
    exit /b
)

:: Create VBScript to generate shortcuts (Batch cannot do this natively)
set "VBS_SCRIPT=%TEMP%\CreateShortcut.vbs"

echo [INFO] Registering Logger.exe to Startup...
echo Set oWS = WScript.CreateObject("WScript.Shell") > "%VBS_SCRIPT%"
echo sLinkFile = "%STARTUP_FOLDER%\PLC_Logger.lnk" >> "%VBS_SCRIPT%"
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> "%VBS_SCRIPT%"
echo oLink.TargetPath = "%LOGGER_EXE%" >> "%VBS_SCRIPT%"
echo oLink.WorkingDirectory = "%~dp0" >> "%VBS_SCRIPT%"
echo oLink.Description = "PLC Data Ingestor" >> "%VBS_SCRIPT%"
echo oLink.Save >> "%VBS_SCRIPT%"
cscript /nologo "%VBS_SCRIPT%"

echo [INFO] Registering DataAPI.exe to Startup...
echo Set oWS = WScript.CreateObject("WScript.Shell") > "%VBS_SCRIPT%"
echo sLinkFile = "%STARTUP_FOLDER%\PLC_DataAPI.lnk" >> "%VBS_SCRIPT%"
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> "%VBS_SCRIPT%"
echo oLink.TargetPath = "%API_EXE%" >> "%VBS_SCRIPT%"
echo oLink.WorkingDirectory = "%~dp0" >> "%VBS_SCRIPT%"
echo oLink.Description = "PLC Edge Sidecar API" >> "%VBS_SCRIPT%"
echo oLink.Save >> "%VBS_SCRIPT%"
cscript /nologo "%VBS_SCRIPT%"

:: Cleanup
del "%VBS_SCRIPT%"

echo.
echo ==================================================
echo   SUCCESS: Shortcuts created in Startup folder.
echo   Logger and API will now start with Windows.
echo ==================================================
echo.
pause
