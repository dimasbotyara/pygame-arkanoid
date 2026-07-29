@echo off
title Cyberpunk Arkanoid
cd /d "%~dp0"

echo Launching Cyberpunk Arkanoid...
if exist ".venv\Scripts\python.exe" (
    .venv\Scripts\python.exe main.py
) else (
    python main.py
)
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo An error occurred. Make sure Python and dependencies are installed.
    pause
)
