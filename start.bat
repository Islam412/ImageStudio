@echo off
setlocal
cd /d "%~dp0"
title ImageStudio
set "PY=venv\Scripts\python.exe"

if exist "%PY%" goto requirements
for %%V in (3.13 3.12 3.11 3.14) do (
  py -%%V --version >nul 2>nul && py -%%V -m venv venv && goto requirements
)
echo Python 3.11 - 3.14 was not found. Install it with: py install 3.13
pause
exit /b 1

:requirements
rem Install only on first run or when requirements.txt changes.
fc /b requirements.txt venv\requirements.installed >nul 2>nul && goto run
echo Installing core requirements...
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto install_error
copy /y requirements.txt venv\requirements.installed >nul

:run
echo Starting ImageStudio at http://127.0.0.1:8002
echo Press CTRL+C to stop.
"%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port 8002
pause
exit /b 0

:install_error
echo Dependency installation failed. Review the error above.
pause
exit /b 1
