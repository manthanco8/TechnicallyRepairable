@echo off
title Launch Repairability Intelligence (Streamlit)
echo ========================================================
echo   Launching Repairability Intelligence Dashboard...
echo ========================================================
echo.

cd /d "%~dp0grout_bhar_denge"

if exist "C:\Users\spars\.gemini\antigravity\scratch\.venv_ri\Scripts\python.exe" (
    echo Starting Streamlit app with pre-installed environment...
    "C:\Users\spars\.gemini\antigravity\scratch\.venv_ri\Scripts\python.exe" -m streamlit run app.py
) else (
    echo Using system Python...
    python -m streamlit run app.py
)

pause
