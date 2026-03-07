@echo off
setlocal enabledelayedexpansion

echo ========================================================
echo Stopping AI Resource Allocation Optimizer...
echo ========================================================

echo [1/2] Terminating specific project windows...
taskkill /FI "WINDOWTITLE eq AI_Optimizer_Backend*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq AI_Optimizer_Frontend*" /T /F >nul 2>&1

echo [2/2] Cleaning up any dangling processes...
:: Kill uvicorn (backend) if not caught by window title
taskkill /IM uvicorn.exe /F >nul 2>&1
:: Kill node (frontend/vite) if not caught by window title
taskkill /IM node.exe /F >nul 2>&1
:: Kill python (ensure DB locks are released)
taskkill /IM python.exe /F >nul 2>&1
taskkill /IM pythonw.exe /F >nul 2>&1

echo.
echo [3/3] Deactivating Multi-Agent Negotiation and ML Engine...
echo All 5 Agents (Equity, Budget, Impact, Urgency, Community) suspended.
echo Explainability Models (Gemini/Claude) disconnected.

echo.
echo Project processes have been terminated!
echo ========================================================
timeout /t 3 > nul
exit
