@echo off
REM Test runner for ECDSA Nonce Reuse Detector
REM Windows PowerShell

echo ====================================================================
echo ECDSA Nonce Reuse Detector - Component Tests
echo ====================================================================
echo.

REM Activate virtual environment
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
) else (
    echo ERROR: Virtual environment not found
    echo Please run install.bat first
    pause
    exit /b 1
)

echo [Test 1] Key Recovery Engine
echo --------------------------------------------------------------------
python src\key_recovery.py
if errorlevel 1 (
    echo FAILED
    pause
    exit /b 1
)
echo.

echo [Test 2] Validator
echo --------------------------------------------------------------------
python src\validator.py
if errorlevel 1 (
    echo FAILED
    pause
    exit /b 1
)
echo.

echo [Test 3] Signature Extractor
echo --------------------------------------------------------------------
python src\signature_extractor.py
if errorlevel 1 (
    echo FAILED
    pause
    exit /b 1
)
echo.

echo [Test 4] Collision Detector
echo --------------------------------------------------------------------
python src\collision_detector.py
if errorlevel 1 (
    echo FAILED
    pause
    exit /b 1
)
echo.

echo [Test 5] Blockchain Scanner
echo --------------------------------------------------------------------
python src\blockchain_scanner.py
if errorlevel 1 (
    echo FAILED
    pause
    exit /b 1
)
echo.

echo [Test 6] Evidence Logger
echo --------------------------------------------------------------------
python src\logger.py
if errorlevel 1 (
    echo FAILED
    pause
    exit /b 1
)
echo.

echo ====================================================================
echo All Component Tests Passed!
echo ====================================================================
echo.
echo To run unit tests:
echo   pytest tests\ -v
echo.
echo To run a real scan (small):
echo   python src\main.py --start-block 2500000 --end-block 2500010
echo.
echo ====================================================================
pause
