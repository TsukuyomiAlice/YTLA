@echo off
title Flask Backend Server
setlocal

echo ==============================
echo Starting Flask Backend Server...
echo ==============================

set "SCRIPT_DIR=%~dp0"
set "BACKEND_DIR=%SCRIPT_DIR%ytla_plan"
set "VENV_PYTHON=%SCRIPT_DIR%venv\Scripts\python.exe"

pushd "%BACKEND_DIR%"
if errorlevel 1 (
    echo ERROR: Cannot open backend directory: "%BACKEND_DIR%"
    pause
    exit /b 1
)

echo Current Directory: %cd%
echo.

set "PYTHONPATH=%SCRIPT_DIR%"
echo PYTHONPATH: %PYTHONPATH%
echo.

rem Prefer the project virtual environment, then fall back to the py launcher or python.
if exist "%VENV_PYTHON%" (
    set "PYTHON_CMD="%VENV_PYTHON%""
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
echo Install Python 3 or create the project virtual environment at:
echo   %SCRIPT_DIR%venv
popd
pause
exit /b 1

:run
%PYTHON_CMD% -c "import flask" >nul 2>&1
if errorlevel 1 (
    echo ERROR: Flask is not installed for the selected Python interpreter.
    echo Install the backend dependencies with:
    echo   %PYTHON_CMD% -m pip install -r "%BACKEND_DIR%\requirements.txt"
    popd
    pause
    exit /b 1
)

echo Using Python:
%PYTHON_CMD% --version
echo.
echo Starting server at http://127.0.0.1:5000 ...
echo Press Ctrl+C to stop the server.
echo.

%PYTHON_CMD% app.py

set "EXIT_CODE=%ERRORLEVEL%"
popd
echo.
if not "%EXIT_CODE%"=="0" (
    echo Backend exited with code %EXIT_CODE%.
)
pause
exit /b %EXIT_CODE%
