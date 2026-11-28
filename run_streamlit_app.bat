@echo off
setlocal
title Repairability Intelligence - Streamlit Dashboard

cd /d "%~dp0"

echo ================================================
echo   Repairability Intelligence
echo ================================================
echo.

where py >nul 2>nul
if %errorlevel%==0 (
    set "PYTHON=py -3"
) else (
    set "PYTHON=python"
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating Python virtual environment...
    %PYTHON% -m venv .venv
    if errorlevel 1 goto :error
)

echo [2/3] Checking and installing Python dependencies...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto :error

echo [3/3] Starting Streamlit dashboard...
".venv\Scripts\python.exe" -m streamlit run grout_bhar_denge\app.py
if errorlevel 1 goto :error

goto :end

:error
echo.
echo [ERROR] Setup or launch failed. Check that Python 3.10+ is installed.
echo If this continues, open PowerShell in this folder and follow README.md.
pause
exit /b 1

:end
endlocal
