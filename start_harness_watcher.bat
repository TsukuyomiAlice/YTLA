@echo off
chcp 65001 >nul
title Harness Board Watcher
setlocal

echo ==============================
echo Starting Harness Board Watcher...
echo ==============================

set "SCRIPT_DIR=%~dp0"
set "WATCHER_SCRIPT=%SCRIPT_DIR%ytla_plan\features\deepseek_harness\modules\harness_board\script\scriptHarnessBoardWatcher.py"
set "VENV_PYTHON=%SCRIPT_DIR%venv\Scripts\python.exe"

set "PYTHONPATH=%SCRIPT_DIR%"
cd /d "%SCRIPT_DIR%"

if exist "%VENV_PYTHON%" (
    set "PYTHON_CMD=%VENV_PYTHON%"
    goto :run
)

py -3 --version >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=py -3"
    goto :run
)

python --version >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=python"
    goto :run
)

echo ERROR: No usable Python interpreter found.
pause
exit /b 1

:run
if not exist "%WATCHER_SCRIPT%" (
    echo ERROR: Watcher script not found:
    echo   %WATCHER_SCRIPT%
    pause
    exit /b 1
)

echo Using Python:
%PYTHON_CMD% --version
echo Watching: http://127.0.0.1:5000
echo Press Ctrl+C to stop the watcher.
echo.

%PYTHON_CMD% -u "%WATCHER_SCRIPT%" %*
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
    echo Watcher exited with code %EXIT_CODE%.
)
pause
exit /b %EXIT_CODE%
