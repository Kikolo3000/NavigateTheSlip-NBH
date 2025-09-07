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

REM Check if we're in the correct directory
if not exist "specs.md" (
    echo Error: Please run this script from the project root directory
    echo Expected files/directories: specs.md, backend\, frontend\
    pause
    exit /b 1
)

if not exist "backend" (
    echo Error: backend directory not found
    pause
    exit /b 1
)

if not exist "frontend" (
    echo Error: frontend directory not found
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
        echo SUPABASE_URL=your_supabase_url_here
        echo SUPABASE_KEY=your_supabase_key_here
    ) > .env
    echo Please edit .env and re-run.
    pause & exit /b 1
)

set "VALIDATION_TRY=0"
:validate_env
set /a VALIDATION_TRY+=1
set "ENV_CHECK="
for /f "usebackq delims=" %%R in (`python -c "import os,sys;\ntry:\n import dotenv\n from dotenv import load_dotenv, dotenv_values\n load_dotenv()\n vals=dotenv_values()\nexcept Exception as e:\n print('PY_ERR:'+str(e)); sys.exit(0)\nreq=['GEMINI_API_KEY','SUPABASE_URL','SUPABASE_KEY']\nmissing=[k for k in req if not vals.get(k) or str(vals.get(k)).startswith('your_')]\nprint('OK' if not missing else 'MISSING:'+','.join(missing))" 2^>nul`) do set "ENV_CHECK=%%R"

if not defined ENV_CHECK (
    if %VALIDATION_TRY% LSS 2 (
        echo python-dotenv not present yet - installing minimal dependency...
        pip show python-dotenv >nul 2>&1 || pip install python-dotenv >nul 2>&1
        goto validate_env
    ) else (
        echo Warning: Could not run Python validator. Falling back to simple parser.
        set "ENV_CHECK=FALLBACK"
    )
)

if "%ENV_CHECK:~0,6%"=="PY_ERR" (
    if %VALIDATION_TRY% LSS 2 (
        echo Encountered python error: %ENV_CHECK%
        echo Attempting python-dotenv install...
        pip install python-dotenv >nul 2>&1
        goto validate_env
    ) else (
        echo Warning: Python validation error persisted: %ENV_CHECK%
        set "ENV_CHECK=FALLBACK"
    )
)

if /I "%ENV_CHECK%"=="FALLBACK" (
    REM Very simple fallback: search lines for required keys and ensure value not placeholder
    for %%K in (GEMINI_API_KEY SUPABASE_URL SUPABASE_KEY) do (
        set "FOUND_%%K="
    )
    for /f "usebackq tokens=* delims=" %%L in (".env") do (
        set "L=%%L"
        if defined L if not "!L:~0,1!"=="#" (
            for %%K in (GEMINI_API_KEY SUPABASE_URL SUPABASE_KEY) do (
                echo !L! | findstr /b /c:"%%K=" >nul && (
                    for /f "tokens=1* delims==" %%A in ("!L!") do if not "%%B"=="" if /I not "%%B:~0,5!"=="your_" set "FOUND_%%K=1"
                )
            )
        )
    )
    set "MISSING_LIST="
    for %%K in (GEMINI_API_KEY SUPABASE_URL SUPABASE_KEY) do if not defined FOUND_%%K set "MISSING_LIST=!MISSING_LIST! %%K"
    if defined MISSING_LIST (
        echo Error: Missing required variables:%MISSING_LIST%
        pause & exit /b 1
    ) else (
        echo All required environment variables are set (fallback parser)
        if %DEBUG_MODE%==1 for %%V in (GEMINI_API_KEY SUPABASE_URL SUPABASE_KEY) do call :previewVar %%V
    )
    goto after_env_validation
)

if /I "%ENV_CHECK:~0,7%"=="MISSING:" (
    echo Error: Missing required variables: %ENV_CHECK:~8%
    if %DEBUG_MODE%==1 (
        echo --- .env contents (non-comment) ---
        for /f "usebackq tokens=* delims=" %%L in (".env") do if not "%%~L"=="" if not "%%~L"=="#" if /I not "%%~L:~0,1%%"=="#" echo %%L | findstr /v /r /c:"^#"
        echo ------------------------------------
    )
    echo Please update your .env file with the correct values
    pause & exit /b 1
) else (
    echo All required environment variables are set
    if %DEBUG_MODE%==1 (
        echo ENV_CHECK=%ENV_CHECK%
        echo Showing previews:
        for %%V in (GEMINI_API_KEY SUPABASE_URL SUPABASE_KEY) do call :previewVar %%V
    )
)

:after_env_validation

REM Check if backend requirements file exists
if not exist "backend\requirements.txt" (
    echo Creating backend\requirements.txt...
    (
        echo fastapi==0.104.1
        echo uvicorn[standard]==0.24.0
        echo python-dotenv==1.0.0
        echo supabase==2.0.2
        echo google-generativeai==0.3.2
        echo python-multipart==0.0.6
        echo pydantic==2.5.0
        echo httpx==0.25.2
        echo pytest==7.4.3
        echo pytest-asyncio==0.21.1
        echo requests==2.31.0
        echo Pillow==10.1.0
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
        echo         "has_supabase_url": bool^(os.getenv^("SUPABASE_URL"^)^),
        echo         "has_supabase_key": bool^(os.getenv^("SUPABASE_KEY"^)^)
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