@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Greek RAG Portable - v2 (with OCR)

REM Get the directory of this script - ALL paths are relative
set "APP_DIR=%~dp0"

REM Look for python-embed in these locations (relative to app folder):
set "PYTHON_EXE="

REM Location 1: Inside app folder\python-embed
if exist "%APP_DIR%python-embed\python.exe" (
    set "PYTHON_EXE=%APP_DIR%python-embed\python.exe"
    goto :found
)

REM Location 2: App folder\..\python-embed (sibling folder)
for %%I in ("%APP_DIR%..") do set "PARENT=%%~fI"
if exist "%PARENT%\python-embed\python.exe" (
    set "PYTHON_EXE=%PARENT%\python-embed\python.exe"
    goto :found
)

REM Location 3: App folder\..\..\python-embed
for %%I in ("%PARENT%\..") do set "GRANDPARENT=%%~fI"
if exist "%GRANDPARENT%\python-embed\python.exe" (
    set "PYTHON_EXE=%GRANDPARENT%\python-embed\python.exe"
    goto :found
)

REM Location 4: App folder\..\..\..\python-embed (3 levels up - PORTABLEeRAG root)
for %%I in ("%GRANDPARENT%\..") do set "GREATGRANDPARENT=%%~fI"
if exist "%GREATGRANDPARENT%\python-embed\python.exe" (
    set "PYTHON_EXE=%GREATGRANDPARENT%\python-embed\python.exe"
    goto :found
)

echo.
echo ============================================================
echo   ERROR: python-embed not found!
echo ============================================================
echo.
echo Searched:
echo   1. %APP_DIR%python-embed\
echo   2. %PARENT%\python-embed\
echo   3. %GRANDPARENT%\python-embed\
echo   4. %GREATGRANDPARENT%\python-embed\
echo.
echo To use on a new laptop, copy the python-embed folder
echo into one of the locations above, OR copy the entire
echo PORTABLEeRAG folder structure.
echo.
pause
exit /b 1

:found
echo Using Python: %PYTHON_EXE%
echo.
echo Starting Greek Public Documents RAG v2...
echo.

REM Change to app directory
cd /d "%APP_DIR%"

REM Launch via wrapper script
"%PYTHON_EXE%" "%APP_DIR%run_app.py"

if errorlevel 1 (
    echo.
    echo Application exited with error code: %errorlevel%
    echo.
    pause
)

endlocal
