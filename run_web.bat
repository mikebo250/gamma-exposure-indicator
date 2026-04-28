@echo off
title GEX Indicator - Web App Launcher
echo.
echo  ================================================
echo   GEX Indicator - Starting Web App
echo  ================================================
echo.

:: Start the FastAPI backend in a new window
echo  [1/2] Starting API server on http://localhost:8001 ...
start "GEX API Server" cmd /k "cd /d "%~dp0" && call conda activate finance && uvicorn web.api:app --host 127.0.0.1 --port 8001 --reload"

:: Give uvicorn a moment to start before the frontend tries to proxy
timeout /t 4 /nobreak > nul

:: Start the Vite dev server in a new window
echo  [2/2] Starting frontend on http://localhost:5173 ...
start "GEX Frontend" cmd /k "cd /d "%~dp0web\frontend" && npm run dev"

:: Wait a bit then open the browser automatically
timeout /t 6 /nobreak > nul
echo.
echo  Opening browser...
start http://localhost:5173

echo.
echo  ================================================
echo   Both servers are running.
echo   Close the two new windows to stop them.
echo  ================================================
echo.
pause
