@echo off
title DeepQShield - AI Forensics & Post-Quantum Evidence Packaging
echo =================================================================
echo  DEEPQSHIELD - AI FORENSICS & POST-QUANTUM PACKAGING PLATFORM
echo =================================================================
echo.

set SCRIPT_DIR=%~dp0
cd /d "%SCRIPT_DIR%"

set PYTHON_EXE=%SCRIPT_DIR%.venv\Scripts\python.exe
if not exist "%PYTHON_EXE%" (
    set PYTHON_EXE=python
)

echo [INIT] Python Interpreter: %PYTHON_EXE%
echo [INIT] Starting DeepQShield Backend on http://127.0.0.1:8000 ...
start "" http://localhost:8000
"%PYTHON_EXE%" backend\run_backend.py
pause
