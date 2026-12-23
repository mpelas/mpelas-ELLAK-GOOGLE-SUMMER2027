@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Greek Public Documents RAG - Portable Edition

set "APP_DIR=%~dp0"
set "PYTHON_EMBED=%APP_DIR%python-embed\python.exe"
set "PORTABLE_LIB=%APP_DIR%portable_lib"

echo ==============================================================
echo   GREEK PUBLIC DOCUMENTS RAG - PORTABLE EDITION
echo   No install required - runs from any location (USB friendly)
echo ==============================================================
echo.

REM Check if python-embed exists, if not, offer to setup
if not exist "%PYTHON_EMBED%" (
    echo Python embedded runtime not found.
    echo.
    choice /C YN /M "Run first-time setup (one-time, ~200MB download)?"
    if errorlevel 2 goto :exit
    call :setup_portable
    if errorlevel 1 goto :error
)

REM Check if portable lib exists
if not exist "%PORTABLE_LIB%" (
    echo Portable library not found. Running first-time setup...
    call :setup_portable
    if errorlevel 1 goto :error
)

REM Set up environment for portable execution
set "PYTHONPATH=%PORTABLE_LIB%;%APP_DIR%"
set "PYTHONNOUSERSITE=1"

REM Launch the app
echo Starting application...
echo.
"%PYTHON_EMBED%" "%APP_DIR%tkinter_app_v2.py"

if errorlevel 1 (
    echo.
    echo Application exited with error.
    pause
)
goto :exit

:setup_portable
cls
echo ==============================================================
echo   FIRST-TIME PORTABLE SETUP
echo   This downloads Python and required libraries (~200MB)
echo   No administrator rights required
echo ==============================================================
echo.
echo [1/4] Checking for Python embedded runtime...

if not exist "%PYTHON_EMBED%" (
    echo      Python not found. Please place python-embed folder in:
    echo      %APP_DIR%
    echo      Or run setup from the PORTABLEeRAG parent folder.
    echo.
    pause
    exit /b 1
)

echo      Found: %PYTHON_EMBED%
echo.

echo [2/4] Creating portable library directory...
if not exist "%PORTABLE_LIB%" mkdir "%PORTABLE_LIB%"
echo      Created: %PORTABLE_LIB%
echo.

echo [3/4] Installing required packages to portable library...
echo      This may take a few minutes. Do not close this window.
echo.

"%PYTHON_EMBED%" -m pip install --target "%PORTABLE_LIB%" --no-warn-script-location ^
    pypdf chromadb pytesseract pymupdf Pillow 2>nul

if errorlevel 1 (
    echo.
    echo WARNING: Some packages failed to install.
    echo The app may have limited functionality.
    echo.
)

echo [4/4] Setup complete!
echo.
echo You can now run this app from any location.
echo.
pause
exit /b 0

:error
cls
echo ==============================================================
echo   SETUP FAILED
echo ==============================================================
echo.
echo The portable setup could not complete.
echo.
echo Possible causes:
echo   - WatchGuard EDR is blocking pip/pip install
echo   - No internet connection
echo   - Insufficient disk space
echo.
echo Manual workaround:
echo   1. Copy python-embed folder from PORTABLEeRAG parent folder
echo   2. Run this batch file again
echo.
pause
exit /b 1

:exit
endlocal
