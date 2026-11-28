@echo off
title Launch React Website
echo ========================================================
echo   Launching Repairability Intelligence (React/Vite)...
echo ========================================================
echo.

cd /d "%~dp0repairability-website"

where npm >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Node.js / npm is not installed or not in PATH!
    echo.
    echo Please install Node.js first by running in PowerShell:
    echo    winget install OpenJS.NodeJS.LTS
    echo.
    echo Then restart this script.
    echo.
    pause
    exit /b
)

if not exist "node_modules\" (
    echo Installing dependencies (first run only)...
    npm install
)

echo Starting Vite development server...
npm run dev

pause
