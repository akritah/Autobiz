@echo off
REM AutoBiz AI Business Manager - Start All Services
REM Windows Batch File Version

setlocal enabledelayedexpansion

title AutoBiz AI Business Manager - Startup

echo.
echo ========================================
echo  AutoBiz AI Business Manager - Startup
echo ========================================
echo.

REM Get the root directory
set rootDir=%~dp0
set backendDir=%rootDir%backend
set frontendDir=%rootDir%frontend

REM Check if directories exist
if not exist "%backendDir%" (
    echo Error: Backend directory not found
    pause
    exit /b 1
)

if not exist "%frontendDir%" (
    echo Error: Frontend directory not found
    pause
    exit /b 1
)

REM Kill any existing Node processes
echo Cleaning up old processes...
taskkill /F /IM node.exe >nul 2>&1

REM Start Backend
echo.
echo Starting Backend (FastAPI on port 8000)...
start "AutoBiz Backend" cmd /k "cd /d "%backendDir%" && venv\Scripts\activate.bat && python -m uvicorn main:app --host 0.0.0.0 --port 8000"
timeout /t 2 /nobreak

REM Start Frontend
echo Starting Frontend (Next.js on port 3000)...
start "AutoBiz Frontend" cmd /k "cd /d "%frontendDir%" && npm run dev"
timeout /t 2 /nobreak

echo.
echo ========================================
echo  Services Starting...
echo ========================================
echo.
echo Backend (FastAPI):
echo   URL: http://localhost:8000
echo   Docs: http://localhost:8000/docs
echo.
echo Frontend (Next.js):
echo   URL: http://localhost:3000
echo.
echo ========================================
echo.
echo Open your browser and go to:
echo   http://localhost:3000
echo.
echo Press any key to continue...
echo.
pause
