@echo off
echo Starting Supply Chain BI - Backend API...
cd /d "%~dp0"
cd backend
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
pause
