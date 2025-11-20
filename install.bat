@echo off
REM Installation script for ECDSA Nonce Reuse Detector
REM Windows PowerShell

echo ====================================================================
echo ECDSA Nonce Reuse Detector - Installation
echo ====================================================================
echo.

REM Check Python installation
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from python.org
    pause
    exit /b 1
)

echo [1/4] Python found
python --version

REM Create virtual environment
echo.
echo [2/4] Creating virtual environment...
if exist venv (
    echo   Virtual environment already exists
) else (
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
    echo   ✓ Virtual environment created
)

REM Activate virtual environment and install dependencies
echo.
echo [3/4] Installing dependencies...
call venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)
echo   ✓ Dependencies installed

REM Create necessary directories
echo.
echo [4/4] Setting up directories...
if not exist "data\signatures" mkdir "data\signatures"
if not exist "data\test_data" mkdir "data\test_data"
if not exist "logs" mkdir "logs"
if not exist "results" mkdir "results"
echo   ✓ Directories created

echo.
echo ====================================================================
echo Installation Complete!
echo ====================================================================
echo.
echo To use the detector:
echo   1. Activate virtual environment: venv\Scripts\activate
echo   2. Run detector: python src\main.py --start-block 2500000 --end-block 2510000
echo.
echo For testing: run_test.bat
echo.
echo ====================================================================
pause
