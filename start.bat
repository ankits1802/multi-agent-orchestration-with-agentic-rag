@echo off
REM ============================================================
REM  Multi-Agent Sales Intelligence Platform — Startup Script
REM  Launches both backend (FastAPI) and frontend (Next.js)
REM ============================================================
title Sales Intelligence Platform

echo.
echo  ============================================================
echo   Multi-Agent Sales Intelligence Platform
echo   Starting backend and frontend servers...
echo  ============================================================
echo.

REM --- Configuration ---
set BACKEND_DIR=%~dp0backend
set FRONTEND_DIR=%~dp0frontend
set VENV_DIR=%~dp0.venv

REM --- Check Python virtual environment ---
if exist "%VENV_DIR%\Scripts\python.exe" (
    set PYTHON=%VENV_DIR%\Scripts\python.exe
    echo  [OK] Virtual environment found: %VENV_DIR%
) else (
    set PYTHON=python
    echo  [--] No venv found, using system Python
)

REM --- Check if sample data exists, generate if not ---
if not exist "%BACKEND_DIR%\data\sample_sales.csv" (
    echo  [..] Generating sample sales data...
    %PYTHON% "%BACKEND_DIR%\data\generate_sample_data.py"
    if errorlevel 1 (
        echo  [!!] Failed to generate sample data
    ) else (
        echo  [OK] Sample data generated
    )
) else (
    echo  [OK] Sample data already exists
)

REM --- Check if node_modules exist ---
if not exist "%FRONTEND_DIR%\node_modules" (
    echo  [..] Installing frontend dependencies...
    cd /d "%FRONTEND_DIR%"
    call npm install
    cd /d "%~dp0"
    echo  [OK] Frontend dependencies installed
) else (
    echo  [OK] Frontend dependencies already installed
)

echo.
echo  Starting servers...
echo  -----------------------------------------------------------
echo   Backend:  http://localhost:8001  (FastAPI + Agents)
echo   Frontend: http://localhost:3000  (Next.js UI)
echo  -----------------------------------------------------------
echo.
echo  Press Ctrl+C in either window to stop.
echo.

REM --- Start backend in a new window ---
start "Backend - Sales Intelligence" cmd /k "cd /d %BACKEND_DIR% && %PYTHON% main.py"

REM --- Small delay to let backend start ---
timeout /t 3 /nobreak > nul

REM --- Start frontend in a new window ---
start "Frontend - Sales Intelligence" cmd /k "cd /d %FRONTEND_DIR% && npm run dev"

REM --- Wait a bit then open the browser ---
timeout /t 5 /nobreak > nul
start http://localhost:3000

echo.
echo  [OK] Both servers launched. Browser opening...
echo  Close this window at any time.
echo.
pause
