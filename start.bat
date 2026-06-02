@echo off
echo ============================================
echo  NeuroTwin - AI Digital Twin Startup
echo ============================================

echo.
echo [1/2] Starting Backend (FastAPI)...
cd /d %~dp0backend
start "NeuroTwin Backend" cmd /k "pip install -r ..\requirements.txt -q && uvicorn main:app --reload --port 8000"

echo.
echo [2/2] Starting Frontend (React)...
cd /d %~dp0frontend
start "NeuroTwin Frontend" cmd /k "npm start"

echo.
echo Dashboard will open at: http://localhost:3000
echo API docs available at:  http://localhost:8000/docs
echo.
pause
