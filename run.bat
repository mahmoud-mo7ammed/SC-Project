@echo off
rem Start CryptoLab on Windows (double-click this file).
rem Creates the virtual environment and installs the libraries the first time.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo First run: creating the virtual environment...
    where py >nul 2>nul && (py -m venv .venv) || (python -m venv .venv)
    if not exist ".venv\Scripts\python.exe" (
        echo Python 3.10+ was not found. Install it from https://www.python.org/downloads/
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

".venv\Scripts\python.exe" main.py %*
if errorlevel 1 pause
