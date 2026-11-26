#!/usr/bin/env pwsh
# AutoBiz AI Business Manager - Start All Services
# This script starts both the backend and frontend servers

$ErrorActionPreference = "Stop"

Write-Host "AutoBiz AI Business Manager - Startup Script" -ForegroundColor Cyan
Write-Host "=" * 50 -ForegroundColor Cyan
Write-Host ""

# Get the root directory
$rootDir = $PSScriptRoot
$backendDir = Join-Path $rootDir "backend"
$frontendDir = Join-Path $rootDir "frontend"

# Check if directories exist
if (!(Test-Path $backendDir)) {
    Write-Host "Backend directory not found at $backendDir" -ForegroundColor Red
    exit 1
}

if (!(Test-Path $frontendDir)) {
    Write-Host "Frontend directory not found at $frontendDir" -ForegroundColor Red
    exit 1
}

# Kill any existing Node.js processes
Write-Host "Cleaning up old processes..." -ForegroundColor Yellow
Get-Process node -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

# Start Backend
Write-Host ""
Write-Host "Starting Backend (FastAPI on port 8000)..." -ForegroundColor Green
Push-Location $backendDir

# Check if venv exists
if (!(Test-Path "venv")) {
    Write-Host "Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv venv
    & ".\venv\Scripts\Activate.ps1"
    pip install -q -r requirements.txt
    Write-Host "Virtual environment ready" -ForegroundColor Green
} else {
    & ".\venv\Scripts\Activate.ps1"
}

# Start backend in background
Start-Process pwsh -ArgumentList "-NoExit -Command `"cd '$backendDir'; .\venv\Scripts\Activate.ps1; python -m uvicorn main:app --host 0.0.0.0 --port 8000`"" -NoNewWindow

Pop-Location
Start-Sleep -Seconds 2

# Start Frontend
Write-Host ""
Write-Host "Starting Frontend (Next.js on port 3000)..." -ForegroundColor Green
Push-Location $frontendDir

# Check if node_modules exists
if (!(Test-Path "node_modules")) {
    Write-Host "Installing frontend dependencies..." -ForegroundColor Yellow
    npm install -q
    Write-Host "Dependencies installed" -ForegroundColor Green
}

# Start frontend in new window
Start-Process pwsh -ArgumentList "-NoExit -Command `"cd '$frontendDir'; npm run dev`""

Pop-Location

# Wait a bit for servers to start
Start-Sleep -Seconds 3

# Check if ports are listening
Write-Host ""
Write-Host "Servers Starting Up..." -ForegroundColor Green
Write-Host ""

$backendReady = $false
$frontendReady = $false

# Check backend
try {
    $backendReady = (netstat -ano | findstr ":8000" -q) -and $true
} catch {
    $backendReady = $false
}

# Check frontend
try {
    $frontendReady = (netstat -ano | findstr ":3000" -q) -and $true
} catch {
    $frontendReady = $false
}

Write-Host ""
Write-Host "=" * 50 -ForegroundColor Cyan
Write-Host "SERVICE STATUS:" -ForegroundColor Cyan
Write-Host "=" * 50 -ForegroundColor Cyan
Write-Host ""
Write-Host "Backend (FastAPI):" -ForegroundColor White
Write-Host "  URL: http://localhost:8000" -ForegroundColor Yellow
Write-Host "  Docs: http://localhost:8000/docs" -ForegroundColor Yellow
Write-Host "  Status: $(if ($backendReady) { 'Running' } else { 'Starting...' })" -ForegroundColor $(if ($backendReady) { 'Green' } else { 'Yellow' })
Write-Host ""
Write-Host "Frontend (Next.js):" -ForegroundColor White
Write-Host "  URL: http://localhost:3000" -ForegroundColor Yellow
Write-Host "  Status: $(if ($frontendReady) { 'Running' } else { 'Starting...' })" -ForegroundColor $(if ($frontendReady) { 'Green' } else { 'Yellow' })
Write-Host ""
Write-Host "=" * 50 -ForegroundColor Cyan
Write-Host ""
Write-Host "Open your browser and go to:" -ForegroundColor Cyan
Write-Host "   http://localhost:3000" -ForegroundColor Green
Write-Host ""
Write-Host "Tips:" -ForegroundColor Cyan
Write-Host "   Both servers are running in separate windows" -ForegroundColor White
Write-Host "   API documentation: http://localhost:8000/docs" -ForegroundColor White
Write-Host "   Press Ctrl+C in each window to stop services" -ForegroundColor White
Write-Host ""
Write-Host "AutoBiz AI is ready!" -ForegroundColor Green
