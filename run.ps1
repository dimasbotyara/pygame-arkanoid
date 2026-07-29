# Windows PowerShell Launcher for Cyberpunk Arkanoid
Set-Location -Path $PSScriptRoot

Write-Host "Launching Cyberpunk Arkanoid..." -ForegroundColor Cyan

if (Test-Path ".venv\Scripts\python.exe") {
    & ".venv\Scripts\python.exe" main.py
} else {
    python main.py
}
