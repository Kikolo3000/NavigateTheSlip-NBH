@echo off
setlocal enabledelayedexpansion

REM Optional debug flag
set "DEBUG_MODE=0"
if /I "%~1"=="--debug" set "DEBUG_MODE=1"

REM Navigate the Slip - Local Development Script for Windows
REM This script starts the FastAPI backend and serves the frontend files

echo ========================================
echo   Navigate the Slip - Local Setup
echo ========================================

REM Basic location check (backend + frontend must exist)
if not exist "backend" (
    echo Error: backend directory not found (run from project root)
    pause
    exit /b 1
)

if not exist "frontend" (
    echo Error: frontend directory not found (run from project root)
    pause
    exit /b 1
)

REM Check for Python 3
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is required but not installed
    echo Please install Python 3.8 or later from https://www.python.org/
    pause
    exit /b 1
)

REM Check for pip
pip --version >nul 2>&1
if errorlevel 1 (
    echo Error: pip is required but not installed
    echo Please ensure pip is installed with Python
    pause
    exit /b 1
)

REM Validate .env using Python (more reliable than batch parsing)
echo Checking environment variables...
if not exist .env (
    echo Error: .env file not found. Creating template.
    (
        echo # Navigate the Slip Environment Variables
        echo GEMINI_API_KEY=your_gemini_api_key_here
    ) > .env
    echo Please edit .env and re-run.
    pause & exit /b 1
)

REM Simple GEMINI_API_KEY validation
set "GEMINI_API_KEY="
for /f "usebackq tokens=1* delims==" %%A in (".env") do if /I "%%A"=="GEMINI_API_KEY" set "GEMINI_API_KEY=%%B"
if not defined GEMINI_API_KEY (
    echo Error: GEMINI_API_KEY not set in .env
    pause & exit /b 1
)
if /I "%GEMINI_API_KEY:~0,5%"=="your_" (
    echo Error: GEMINI_API_KEY is still a placeholder value
    pause & exit /b 1
)
echo GEMINI_API_KEY detected.

REM Check if backend requirements file exists
if not exist "backend\requirements.txt" (
    echo Creating backend\requirements.txt...
    (
    echo fastapi
    echo uvicorn
    echo pydantic
    echo google-genai
    echo python-multipart
    echo python-dotenv
    echo Pillow
    echo httpx
    ) > backend\requirements.txt
)

REM Install backend dependencies
echo Installing backend dependencies...
pip install -r backend\requirements.txt
if errorlevel 1 (
    echo Error: Failed to install backend dependencies
    pause
    exit /b 1
)

REM Create basic frontend files if they don't exist
if not exist "frontend\index.html" (
    echo Creating basic frontend files...
    (
        echo ^<!DOCTYPE html^>
        echo ^<html lang="en"^>
        echo ^<head^>
        echo     ^<meta charset="UTF-8"^>
        echo     ^<meta name="viewport" content="width=device-width, initial-scale=1.0"^>
        echo     ^<title^>Navigate the Slip^</title^>
        echo     ^<link rel="stylesheet" href="style.css"^>
        echo ^</head^>
        echo ^<body^>
        echo     ^<div id="app"^>
        echo         ^<h1^>Navigate the Slip^</h1^>
        echo         ^<p^>Game frontend will be loaded here...^</p^>
        echo         ^<div id="game-area"^>
        echo             ^<!-- Game content will be dynamically loaded --^>
        echo         ^</div^>
        echo     ^</div^>
        echo     ^<script src="game.js"^>^</script^>
        echo ^</body^>
        echo ^</html^>
    ) > frontend\index.html

    (
        echo body {
        echo     margin: 0;
        echo     padding: 20px;
        echo     font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        echo     background: linear-gradient^(135deg, #667eea 0%%, #764ba2 100%%^);
        echo     color: white;
        echo     min-height: 100vh;
        echo }
        echo.
        echo #app {
        echo     max-width: 1200px;
        echo     margin: 0 auto;
        echo     text-align: center;
        echo }
        echo.
        echo h1 {
        echo     font-size: 3rem;
        echo     margin-bottom: 2rem;
        echo     text-shadow: 2px 2px 4px rgba^(0,0,0,0.5^);
        echo }
        echo.
        echo #game-area {
        echo     background: rgba^(255,255,255,0.1^);
        echo     border-radius: 15px;
        echo     padding: 2rem;
        echo     margin: 2rem 0;
        echo     backdrop-filter: blur^(10px^);
        echo }
    ) > frontend\style.css

    (
        echo // Navigate the Slip - Frontend Game Logic
        echo.
        echo console.log^('Navigate the Slip - Game Started'^);
        echo.
        echo // Basic game initialization
        echo document.addEventListener^('DOMContentLoaded', function^(^) {
        echo     console.log^('DOM Content Loaded'^);
        echo     initializeGame^(^);
        echo }^);
        echo.
        echo function initializeGame^(^) {
        echo     const gameArea = document.getElementById^('game-area'^);
        echo     gameArea.innerHTML = `
        echo         ^<h2^>Welcome to Navigate the Slip^</h2^>
        echo         ^<p^>The game backend is starting up...^</p^>
        echo         ^<button onclick="testBackend^(^)"^>Test Backend Connection^</button^>
        echo     `;
        echo }
        echo.
        echo async function testBackend^(^) {
        echo     try {
        echo         const response = await fetch^('/api/health'^);
        echo         if ^(response.ok^) {
        echo             alert^('Backend connection successful!'^);
        echo         } else {
        echo             alert^('Backend responded but with an error'^);
        echo         }
        echo     } catch ^(error^) {
        echo         alert^('Could not connect to backend: ' + error.message^);
        echo     }
        echo }
    ) > frontend\game.js
)

REM Create basic main.py if it doesn't exist
if not exist "backend\main.py" (
    echo Creating basic backend main.py...
    (
        echo from fastapi import FastAPI
        echo from fastapi.staticfiles import StaticFiles
        echo from fastapi.responses import HTMLResponse
        echo import os
        echo from dotenv import load_dotenv
        echo.
        echo # Load environment variables
        echo load_dotenv^(^)
        echo.
        echo app = FastAPI^(title="Navigate the Slip API", version="1.0.0"^)
        echo.
        echo # Mount static files ^(frontend^)
        echo app.mount^("/static", StaticFiles^(directory="frontend"^), name="static"^)
        echo.
        echo @app.get^("/"^)
        echo async def root^(^):
        echo     """Serve the main game page"""
        echo     with open^("frontend/index.html", "r"^) as f:
        echo         html_content = f.read^(^)
        echo     return HTMLResponse^(content=html_content^)
        echo.
        echo @app.get^("/api/health"^)
        echo async def health_check^(^):
        echo     """Health check endpoint"""
        echo     return {
        echo         "status": "healthy",
        echo         "message": "Navigate the Slip API is running",
        echo         "version": "1.0.0"
        echo     }
        echo.
        echo @app.get^("/api/config"^)
        echo async def get_config^(^):
        echo     """Get basic configuration ^(without sensitive data^)"""
        echo     return {
        echo         "game_name": "Navigate the Slip",
        echo         "has_gemini_key": bool^(os.getenv^("GEMINI_API_KEY"^)^),
    echo         "has_gemini_key": bool^(os.getenv^("GEMINI_API_KEY"^)^)
        echo     }
        echo.
        echo if __name__ == "__main__":
        echo     import uvicorn
        echo     uvicorn.run^(app, host="0.0.0.0", port=8000, reload=True^)
    ) > backend\main.py
)

REM Start the backend server
echo Starting FastAPI backend server...
cd backend
start /B python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
cd ..

REM Wait a moment for the server to start
timeout /t 3 /nobreak > nul

echo ========================================
echo   Servers are now running!
echo ========================================
echo.
echo Game URL: http://localhost:8000
echo API Health Check: http://localhost:8000/api/health
echo API Config: http://localhost:8000/api/config
echo.
echo Frontend files served from: .\frontend\
echo Backend running from: .\backend\
echo.
echo To access the game:
echo 1. Open your web browser
echo 2. Navigate to http://localhost:8000
echo 3. Start playing Navigate the Slip!
echo.
echo Press any key to stop the server...
pause > nul

REM Kill the uvicorn process
taskkill /F /IM python.exe /T > nul 2>&1
echo Server stopped.
pause

goto :eof

:previewVar
set "_pv_name=%~1"
call set "_pv_val=%%%_pv_name%%%"
if defined _pv_val (
    echo %_pv_name%: !_pv_val:~0,6!**** (len est)
) else (
    echo %_pv_name%: NOT SET
)
exit /b 0