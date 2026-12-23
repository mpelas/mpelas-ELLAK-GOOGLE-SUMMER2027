@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Create Portable Package - Greek RAG

set "APP_DIR=%~dp0"
set "PACKAGE_DIR=%APP_DIR%..\..\Greek-RAG-Portable-Release"

echo ============================================================
echo   CREATE PORTABLE PACKAGE
echo   Greek Public Documents RAG - v2
echo ============================================================
echo.
echo This will create a portable package in:
echo %PACKAGE_DIR%
echo.

REM Create package directory
if not exist "%PACKAGE_DIR%" mkdir "%PACKAGE_DIR%"

REM Copy app source files (small)
echo [1/5] Copying application source files...
copy /y "%APP_DIR%*.py" "%PACKAGE_DIR%\" >nul
copy /y "%APP_DIR%*.bat" "%PACKAGE_DIR%\" >nul
copy /y "%APP_DIR%README*.md" "%PACKAGE_DIR%\" >nul
copy /y "%APP_DIR%requirements*.txt" "%PACKAGE_DIR%\" >nul
if exist "%APP_DIR%docs" xcopy /E /I /Y "%APP_DIR%docs" "%PACKAGE_DIR%\docs" >nul
echo       Done.
echo.

REM Copy portable_lib (OCR packages)
echo [2/5] Copying portable_lib (OCR packages, ~395 MB)...
if exist "%APP_DIR%portable_lib" (
    xcopy /E /I /Y "%APP_DIR%portable_lib" "%PACKAGE_DIR%\portable_lib" >nul
    echo       Done.
) else (
    echo       WARNING: portable_lib not found. OCR will not work.
)
echo.

REM Copy .ocr models
echo [3/5] Copying .ocr models (Greek OCR data, ~121 MB)...
if exist "%APP_DIR%.ocr" (
    xcopy /E /I /Y "%APP_DIR%.ocr" "%PACKAGE_DIR%\.ocr" >nul
    echo       Done.
) else (
    echo       WARNING: .ocr folder not found. OCR models missing.
)
echo.

REM Copy python-embed
echo [4/5] Copying python-embed (~1.6 GB)...
echo       This may take several minutes...
set "PY_EMBED="
for %%I in ("%APP_DIR%..") do set "P1=%%~fI"
for %%I in ("%P1%\..") do set "P2=%%~fI"
for %%I in ("%P2%\..") do set "P3=%%~fI"

if exist "%APP_DIR%python-embed" set "PY_EMBED=%APP_DIR%python-embed"
if not defined PY_EMBED if exist "%P1%\python-embed" set "PY_EMBED=%P1%\python-embed"
if not defined PY_EMBED if exist "%P2%\python-embed" set "PY_EMBED=%P2%\python-embed"
if not defined PY_EMBED if exist "%P3%\python-embed" set "PY_EMBED=%P3%\python-embed"

if not defined PY_EMBED (
    echo ERROR: python-embed not found. Package incomplete.
    exit /b 1
)

REM A working embedded Python needs the Tkinter library, Tcl/Tk data,
REM and an explicit Lib entry in python314._pth.
if not exist "%PY_EMBED%\Lib\tkinter\__init__.py" (
    echo ERROR: Tkinter library missing from embedded Python.
    exit /b 1
)
if not exist "%PY_EMBED%\tcl\tk9.0" (
    echo ERROR: Tcl/Tk runtime missing from embedded Python.
    exit /b 1
)
findstr /X /C:"Lib" "%PY_EMBED%\python314._pth" >nul 2>&1
if errorlevel 1 (
    echo ERROR: python314._pth does not include Lib.
    exit /b 1
)
if exist "%PY_EMBED%\Lib\site-packages\distutils-precedence.pth" (
    echo ERROR: Broken setuptools startup hook remains in embedded Python.
    exit /b 1
)

xcopy /E /I /Y "%PY_EMBED%" "%PACKAGE_DIR%\python-embed" >nul
if errorlevel 1 (
    echo ERROR: Failed to copy embedded Python.
    exit /b 1
)

"%PACKAGE_DIR%\python-embed\python.exe" -c "import tkinter; root = tkinter.Tk(); root.destroy()"
if errorlevel 1 (
    echo ERROR: Packaged Python cannot initialize Tkinter.
    exit /b 1
)
echo       Done. Source: %PY_EMBED%
echo.

REM Create README for package
echo [5/5] Creating package README...
(
echo # Greek Public Documents RAG - Portable Package
 echo.
echo ## Contents
 echo.
echo - *.py, *.bat : Application source files
 echo- portable_lib/ : OCR packages (pymupdf, pytesseract, rapidocr)
echo- .ocr/ : Greek OCR models and language data
echo- python-embed/ : Embedded Python 3.14 runtime
echo- docs/ : Documentation
 echo.
echo ## How to Use
 echo.
echo 1. Copy this entire folder to another laptop (USB stick works)
echo 2. Run: Run_Portable_v2.bat
 echo.
echo ## Requirements
 echo.
echo - Windows 10/11 (64-bit)
echo - No admin rights needed
echo - No internet required (all packages included)
echo.
echo ## Total Size: ~2.1 GB
) > "%PACKAGE_DIR%\README_PACKAGE.txt"
echo       Done.
echo.

echo ============================================================
echo   PACKAGE CREATED!
echo ============================================================
echo.
echo Location: %PACKAGE_DIR%
echo.
echo To use on another laptop:
echo   1. Copy the entire Greek-RAG-Portable-Package folder
echo   2. Run Run_Portable_v2.bat
 echo.
pause

endlocal
