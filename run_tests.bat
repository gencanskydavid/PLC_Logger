@echo off
echo.
echo ==================================================
echo   PLC LOGGER SUITE - AUTOMATED TEST RUNNER
echo ==================================================
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    pause
    exit /b
)

echo [INFO] Running full test suite...
python run_suite.py

if %errorlevel% neq 0 (
    echo.
    echo [CRITICAL] Tests failed! Check test_report.log
    pause
    exit /b
)

echo.
echo [SUCCESS] Everything looks good.
echo.
pause
