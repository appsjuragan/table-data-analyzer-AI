@echo off
SETLOCAL EnableDelayedExpansion

echo [1/4] Killing existing project processes...

:: Kill Backend on port 8000
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8000 ^| findstr LISTENING') do (
    echo Terminating Backend (PID: %%a)...
    taskkill /f /pid %%a >nul 2>&1
)

:: Kill Frontend on port 5173
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :5173 ^| findstr LISTENING') do (
    echo Terminating Frontend (PID: %%a)...
    taskkill /f /pid %%a >nul 2>&1
)

:: Optional: Kill any stray node or python processes that might be vite/uvicorn
:: taskkill /f /im node.exe >nul 2>&1

echo [2/4] Database Check...
if not exist "backend\analysis_sessions.db" (
    echo Initializing database...
)

echo [3/4] Starting Backend (FastAPI)...
cd backend
start "DataShield-Backend" cmd /k ".\venv\Scripts\python -m uvicorn main:app --reload --port 8000"
cd ..

echo [4/4] Starting Frontend (Vite)...
cd frontend
start "DataShield-Frontend" cmd /k "npm run dev"
cd ..

echo.
echo ======================================================
echo  SERVICES STARTING UP
echo ======================================================
echo  Backend:  http://localhost:8000
echo  Frontend: http://localhost:5173
echo ======================================================
echo.
pause
