@echo off
setlocal
rem =====================================================
rem  Subtitle Maker - one-time setup (Windows)
rem  Creates an isolated environment and installs the
rem  exact pinned package versions the tool was tested with.
rem =====================================================

where python >nul 2>&1
if errorlevel 1 (
    echo.
    echo Python 3.10 is not installed or not on PATH.
    echo 1. Download "Windows installer (64-bit)" of Python 3.10.11 from:
    echo    https://www.python.org/downloads/release/python-31011/
    echo 2. During install, tick "Add python.exe to PATH".
    echo 3. Run this file again.
    echo.
    pause
    exit /b 1
)

python -c "import sys; v=sys.version_info; sys.exit(0 if (v[:2]==(3,10) and sys.maxsize>2**32) else 1)"
if errorlevel 1 (
    echo.
    echo This tool is tested with 64-bit Python 3.10 only. Found:
    python -c "import sys; print(' ', sys.version.replace(chr(10),' '))"
    echo Please install Python 3.10.11 64-bit from:
    echo    https://www.python.org/downloads/release/python-31011/
    echo.
    pause
    exit /b 1
)

if not exist "%~dp0.venv\Scripts\python.exe" (
    echo Creating an isolated environment for the tool...
    python -m venv "%~dp0.venv"
    if errorlevel 1 (
        echo Failed to create the virtual environment.
        pause
        exit /b 1
    )
)

echo Installing pinned packages. First-time download is large (several GB)...
"%~dp0.venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 (
    echo pip upgrade failed - check your internet connection and run setup.bat again.
    pause
    exit /b 1
)
"%~dp0.venv\Scripts\python.exe" -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 (
    echo Package installation failed. Check your internet connection,
    echo then run setup.bat again - it will continue where it stopped.
    pause
    exit /b 1
)

echo.
echo Setup finished. From now on, double-click run.bat to start the tool.
pause
