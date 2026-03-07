@echo off
setlocal enabledelayedexpansion

echo ========================================================
echo AI Resource Allocation Optimizer - Fresh Start Protocol
echo ========================================================

echo [1/7] Cleaning environment (cache, temp files, old artifacts)...
:: Remove Python cache and temp files
for /d /r . %%d in (__pycache__) do @(if exist "%%d" rd /s /q "%%d")
if exist ".pytest_cache" rd /s /q ".pytest_cache"
if exist ".hypothesis" rd /s /q ".hypothesis"
if exist "test_output.txt" del /f /q "test_output.txt"
if exist "explained.md" del /f /q "explained.md"

:: Reset Data Layer (Force regeneration)
if not exist "backend\db\app.db" goto SKIP_DB_RESET
del /f /q "backend\db\app.db"
if exist "backend\db\app.db" (
    echo [!] FATAL: Could not delete app.db. Process still locking it!
    echo Please close any programs using the database and try again.
    pause
    exit /b 1
)
:SKIP_DB_RESET

if exist "backend\ml\saved_models\*.json" del /f /q "backend\ml\saved_models\*.json"

echo.
echo [2/7] Checking Dependencies...
echo Checking Python packages...
pip install -r requirements.txt

echo.
echo [3/7] Checking Frontend Health...
if exist "frontend\node_modules\vite\bin\vite.js" goto FRONTEND_HEALTHY

echo [!] Vite structure not found. Running a deep environment repair...
cd frontend
if exist "node_modules" rd /s /q "node_modules"
if exist "package-lock.json" del /f /q "package-lock.json"
echo Installing fresh dependencies (this may take 2-3 minutes)...
call npm install --legacy-peer-deps
cd ..
goto FRONTEND_DONE

:FRONTEND_HEALTHY
echo [OK] Frontend environment looks healthy.
echo Checking for updates...
cd frontend
call npm install --legacy-peer-deps
cd ..

:FRONTEND_DONE

echo.
echo [4/7] Training ML Models (Impact, Urgency, Equity)...
if exist "backend\ml\saved_models\impact_model.json" (
    echo [OK] AI models already trained.
) else (
    python backend/ml/train_all_models.py
)

echo.
echo [5/7] Seeding Database with Historical Audit Logs...
set PYTHONPATH=%PYTHONPATH%;.
if exist "backend\db\app.db" (
    echo [OK] Database already exists.
) else (
    python backend/utils/seed_db.py
)

echo.
echo [6/7] Starting Servers...
echo Starting FastAPI Backend on Port 8000...
start "AI_Optimizer_Backend" cmd /k "python -m uvicorn backend.api.server:app --reload --port 8000"

echo Starting Vite Frontend on Port 5173...
start "AI_Optimizer_Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo [7/7] Finalizing Setup...
echo ========================================================
echo Servers have been launched! 
echo Opening Dashboard in your default browser...
timeout /t 10 > nul
start http://localhost:5173
echo ========================================================
echo  - Frontend: http://localhost:5173
echo  - Backend:  http://127.0.0.1:8000
echo  - API Docs: http://127.0.0.1:8000/docs
echo ========================================================
echo.
pause
