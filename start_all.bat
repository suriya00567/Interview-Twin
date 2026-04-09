@echo off
echo Starting InterviewTwin CPIS Integrated Services...

:: Start AI Engine
start "InterviewTwin AI Engine" cmd /k "cd ai_engine && venv\Scripts\python main.py"

:: Start Main Backend
start "InterviewTwin Backend" cmd /k "cd backend && venv\Scripts\python -m uvicorn main:app --port 8002 --reload"

:: Start Frontend
start "InterviewTwin Frontend" cmd /k "cd frontend && npm run dev"

echo All services are initializing.
echo Frontend: http://localhost:5173
echo Backend: http://localhost:8002
echo AI Engine: http://localhost:8001
echo.
pause
