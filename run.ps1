# Windows PowerShell Launcher for Arkanoid Deluxe
Set-Location -Path $PSScriptRoot

Write-Host "Launching Arkanoid Deluxe..." -ForegroundColor Cyan

if (Test-Path ".venv\Scripts\python.exe") {
    & ".venv\Scripts\python.exe" main.py
} else {
    python main.py
}
