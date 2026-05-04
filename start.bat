@echo off
echo.
echo ==========================================
echo  AI College Assistant - Launcher
echo ==========================================
echo.

:: Kill any leftover stuck processes on our ports
echo Clearing old processes...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8002 " 2^>nul') do taskkill /f /pid %%a >nul 2>&1
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5173 " 2^>nul') do taskkill /f /pid %%a >nul 2>&1
timeout /t 2 /nobreak >nul

:: 1. Start the FastAPI backend (127.0.0.1 avoids firewall issues)
echo [1/2] Starting FastAPI Backend on port 8002...
start "FastAPI Backend" cmd /k "cd /d "%~dp0" && venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8002"

:: Wait for backend to be ready
echo Waiting for backend to start...
timeout /t 5 /nobreak >nul

:: 2. Start the React frontend
echo [2/2] Starting React Frontend...
start "React Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

:: Wait for Vite to start
echo Waiting for frontend to start...
timeout /t 5 /nobreak >nul

:: 3. Open browser
echo Opening browser...
start http://localhost:5173

echo.
echo ==========================================
echo  React App:  http://localhost:5173
echo  API Docs:   http://127.0.0.1:8002/docs
echo ==========================================
echo  Close the two opened CMD windows to stop.
echo ==========================================
pause
