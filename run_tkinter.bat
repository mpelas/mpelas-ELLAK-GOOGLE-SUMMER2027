@echo off
setlocal
set "APP_DIR=%~dp0"

if exist "%APP_DIR%.venv-gpu\Scripts\python.exe" (
    "%APP_DIR%.venv-gpu\Scripts\python.exe" "%APP_DIR%tkinter_app.py"
) else (
    py -3 "%APP_DIR%tkinter_app.py"
    if errorlevel 9009 python "%APP_DIR%tkinter_app.py"
)

if errorlevel 1 (
    echo.
echo Startup failed. Run setup_local.bat first or see README.md.
    pause
)
