@echo off
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
".venv\Scripts\python.exe" -u ".runtime\start-local-all.py"
if errorlevel 1 (
  pause
  exit /b 1
)
start "" "http://127.0.0.1:3000/"
