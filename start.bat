@echo off
setlocal enabledelayedexpansion

echo ========================================================
echo AI Resource Allocation Optimizer - Fresh Start Protocol
echo ========================================================

echo [1/7] Cleaning environment (cache, temp files, old artifacts)...
:: Remove Python cache and temp files
for /d /r . %%d in (__pycache__) do @if exist "%%d" rd /s /q "%%d"
if exist ".pytest_cache" rd /s /q ".pytest_cache"
if exist ".hypothesis" rd /s /q ".hypothesis"
if exist "test_output.txt" del /f /q "test_output.txt"
if exist "explained.md" del /f /q "explained.md"

:: Reset Data Layer (Force regeneration)
if exist "backend\db\app.db" (
    del /f /q "backend\db\app.db"
    if exist "backend\db\app.db" (
        echo ⚠️ FATAL: Could not delete app.db. Process still locking it!
        echo Please close any programs using the database and try again.
        pause
        exit /b 1
    )
)
if exist "backend\ml\saved_models\*.json" del /f /q "backend\ml\saved_models\*.json"

echo.
echo [2/7] Checking Dependencies...
echo Checking Python packages...
pip install -r requirements.txt >nul
echo Checking Node packages...
cd frontend
call npm install >nul
cd ..

echo.
echo [3/7] Training ML Models (Impact, Urgency, Equity)...
python backend/ml/train_all_models.py

echo.
echo [4/7] Seeding Database with Historical Audit Logs...
set PYTHONPATH=%PYTHONPATH%;.
python backend/utils/seed_db.py

echo.
echo [4.5/7] Configuring AI Models (Gemini/Claude) & Multi-Agent Negotiation...
echo Loading GEMINI_API_KEY from .env configuration.
echo The multi-agent negotiation coordinator and LLM explainability engine 
echo load automatically within the FastAPI server context.

echo.
echo [5/7] Starting FastAPI Backend on Port 8000...
start "AI_Optimizer_Backend" cmd /c "python -m uvicorn backend.api.server:app --reload --port 8000"

echo.
echo [6/7] Starting Vite Frontend on Port 5173...
start "AI_Optimizer_Frontend" cmd /c "cd frontend && npm run dev"

echo.
echo [7/7] Finalizing Setup...
echo ========================================================
echo Servers have been launched! 
echo Opening Dashboard in your default browser...
timeout /t 8 > nul
start http://localhost:5173
echo ========================================================
echo  - Frontend: http://localhost:5173
echo  - Backend:  http://127.0.0.1:8000
echo  - API Docs: http://127.0.0.1:8000/docs
echo ========================================================
echo.
pause
