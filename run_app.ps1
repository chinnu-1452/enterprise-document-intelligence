$ErrorActionPreference = "Continue"

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "   Starting Enterprise Document Intelligence Platform...              " -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

$projectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $projectDir) {
    $projectDir = "D:\data science\DL\Enterprise document intelligence"
}
Set-Location $projectDir

Write-Host "`n[1/2] Starting FastAPI Backend on http://127.0.0.1:8000 ..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$projectDir'; Write-Host '--- FASTAPI BACKEND SERVER ---' -ForegroundColor Green; python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload"

Start-Sleep -Seconds 3

Write-Host "[2/2] Starting Streamlit Frontend on http://localhost:8501 ..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$projectDir'; Write-Host '--- STREAMLIT FRONTEND UI ---' -ForegroundColor Green; streamlit run frontend/app.py --server.port 8501"

Write-Host "`n======================================================================" -ForegroundColor Green
Write-Host "   Both servers launched in their own terminal windows!              " -ForegroundColor Green
Write-Host "   - Frontend UI:  http://localhost:8501                             " -ForegroundColor Green
Write-Host "   - Backend API:  http://127.0.0.1:8000/docs                        " -ForegroundColor Green
Write-Host "======================================================================" -ForegroundColor Green
