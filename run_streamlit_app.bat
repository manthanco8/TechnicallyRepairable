@echo off
setlocal
title Repairability Intelligence Dashboard
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating Python virtual environment...
    python -m venv .venv
    if errorlevel 1 goto error
)

call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 goto error

python -m streamlit run app.py
goto end

:error
echo.
echo Setup failed. Check that Python 3.10+ is installed and available as "python".
pause

:end
endlocal
