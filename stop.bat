@echo off
echo ========================================================
echo Stopping AI Resource Allocation Optimizer...
echo ========================================================

taskkill /FI "WINDOWTITLE eq AI_Optimizer_Backend*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq AI_Optimizer_Frontend*" /T /F >nul 2>&1

echo All project terminal windows have been closed.
echo If any ports are still held, close Node or Python manually.
echo ========================================================
pause
