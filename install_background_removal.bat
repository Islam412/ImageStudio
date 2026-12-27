@echo off
cd /d "%~dp0"
if not exist "venv\Scripts\python.exe" (
  echo Run start.bat first to create the virtual environment.
  pause
  exit /b 1
)
echo Installing optional background removal engine...
venv\Scripts\python.exe -m pip install -r requirements-ai.txt
if errorlevel 1 (
  echo Installation failed. This Python version may not have compatible ONNX Runtime wheels yet.
  pause
  exit /b 1
)
echo.
echo Background-removal package installed.
echo IMPORTANT: The first model download requires internet.
echo Start the app and run one background-removal test while online.
echo After the model is cached, it can work offline.
pause
