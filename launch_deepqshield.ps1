# DeepQShield One-Click Windows Launcher (PowerShell)
# Starts FastAPI backend (port 8000) and launches the application

$ErrorActionPreference = "Stop"

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " DEEPQSHIELD - AI FORENSICS & POST-QUANTUM PACKAGING PLATFORM   " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host ""

# Ensure working directory is workspace root
$workspaceRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $workspaceRoot
Write-Host "[INIT] Workspace: $workspaceRoot" -ForegroundColor Green

# Determine Python Executable
$venvPython = Join-Path $workspaceRoot ".venv\Scripts\python.exe"
if (Test-Path $venvPython) {
    $pythonExe = $venvPython
} else {
    $pythonExe = (Get-Command python -ErrorAction SilentlyContinue).Source
}

if (-not $pythonExe) {
    Write-Host "[ERROR] Python 3.11/3.12 executable not found!" -ForegroundColor Red
    exit 1
}

Write-Host "[INIT] Python Interpreter: $pythonExe" -ForegroundColor Green

# Launch FastAPI backend
Write-Host "[INIT] Starting DeepQShield Backend Service on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$backendProcess = Start-Process -FilePath $pythonExe -ArgumentList "backend/run_backend.py" -PassThru

Start-Sleep -Seconds 3

# Check if Vite dev server is preferred or production bundle
Write-Host "[INIT] Opening DeepQShield Platform..." -ForegroundColor Green
Start-Process "http://localhost:8000"

Write-Host ""
Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " DEEPQSHIELD PLATFORM ACTIVE                                    " -ForegroundColor Green
Write-Host " Web Application: http://localhost:8000                          " -ForegroundColor Yellow
Write-Host " API Documentation: http://localhost:8000/docs                  " -ForegroundColor Yellow
Write-Host " Backend PID: $($backendProcess.Id)                              " -ForegroundColor Gray
Write-Host " Press Ctrl+C in this console or close the window to stop.       " -ForegroundColor Gray
Write-Host "=================================================================" -ForegroundColor Cyan

# Wait on backend process
try {
    $backendProcess.WaitForExit()
} finally {
    if (-not $backendProcess.HasExited) {
        Stop-Process -Id $backendProcess.Id -Force
    }
}
