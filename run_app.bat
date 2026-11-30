@echo off
title Enterprise Document Intelligence Launcher
echo ======================================================================
echo    Starting Enterprise Document Intelligence Platform...
echo ======================================================================

cd /d "%~dp0"

echo [1/2] Launching FastAPI Backend on http://127.0.0.1:8000 ...
start "DocIntelligence-Backend" cmd /k "python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload"

echo Waiting for backend initialization...
timeout /t 3 /nobreak >nul

echo [2/2] Launching Streamlit UI on http://localhost:8501 ...
start "DocIntelligence-Frontend" cmd /k "streamlit run frontend/app.py --server.port 8501"

echo Opening browser at http://localhost:8501 ...
timeout /t 2 /nobreak >nul
start http://localhost:8501

echo ======================================================================
echo    Both servers launched successfully!
echo    - Frontend UI: http://localhost:8501
echo    - Backend API: http://127.0.0.1:8000/docs
echo ======================================================================
pause
