@echo off
setlocal
cd /d "%~dp0" || exit /b 1
".venv\Scripts\python.exe" -E edge_demo.py
if errorlevel 1 pause
