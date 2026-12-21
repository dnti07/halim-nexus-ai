@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>nul
if errorlevel 1 (
  python start_private.py
) else (
  py -3 start_private.py
)
if errorlevel 1 pause
