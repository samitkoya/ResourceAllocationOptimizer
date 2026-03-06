@echo off
echo ========================================================
echo AI Resource Allocation Optimizer - Setup ^& Run
echo ========================================================

echo.
echo [1/4] Installing Python Backend Dependencies...
pip install -r requirements.txt

echo.
echo [2/4] Installing Node.js Frontend Dependencies...
cd frontend
call npm install
cd ..

echo.
echo [3/4] Starting FastAPI Backend on Port 8000...
start "AI_Optimizer_Backend" cmd /c "python -m uvicorn backend.api.server:app --reload --port 8000"

echo.
echo [4/4] Starting Vite Frontend on Port 5173...
start "AI_Optimizer_Frontend" cmd /c "cd frontend && npm run dev"

echo.
echo ========================================================
echo Servers have been launched in separate terminal windows!
echo  - Frontend: http://localhost:5173
echo  - Backend:  http://127.0.0.1:8000
echo  - API Docs: http://127.0.0.1:8000/docs
echo ========================================================
echo Please ensure your 'GEMINI_API_KEY' environment variable 
echo is set to use the AI Explanation heuristics locally.
echo To stop the servers, simply run 'stop.bat'.
echo ========================================================
pause
