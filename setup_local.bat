@echo off
setlocal
set "APP_DIR=%~dp0"
set "PYTHON=%APP_DIR%.venv-gpu\Scripts\python.exe"

if not exist "%PYTHON%" (
    py -3 -m venv "%APP_DIR%.venv-gpu"
    if errorlevel 1 python -m venv "%APP_DIR%.venv-gpu"
)

if not exist "%PYTHON%" goto error
"%PYTHON%" -m pip install -r "%APP_DIR%requirements-local.txt"
if errorlevel 1 goto error
"%PYTHON%" -m pip install --no-deps -r "%APP_DIR%requirements-ocr.txt"
if errorlevel 1 goto error
"%PYTHON%" "%APP_DIR%download_ocr_models.py"
if errorlevel 1 goto error

echo.
echo Local setup complete. Run run_tkinter.bat.
pause
exit /b 0

:error
echo.
echo Setup failed. See README.md for the manual commands.
pause
exit /b 1
