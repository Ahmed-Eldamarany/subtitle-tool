@echo off
if not exist "%~dp0.venv\Scripts\pythonw.exe" (
    echo Setup is not done yet - please run setup.bat first.
    pause
    exit /b 1
)
start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0subtitle_tool.py"
