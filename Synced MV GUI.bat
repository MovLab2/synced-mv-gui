@echo off
cd /d "%~dp0"
set "PYEXE=%~dp0.venv\Scripts\python.exe"
if not exist "%PYEXE%" set "PYEXE=python"
echo Starting Synced MV GUI...
start "" http://127.0.0.1:8765/
"%PYEXE%" "%~dp0gui.py"
pause