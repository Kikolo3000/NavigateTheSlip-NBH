@echo off
setlocal

REM Navigate the Slip - Simple Local Runner
echo ========================================
echo   Navigate the Slip - Local Setup
echo ========================================

REM Usage: run_local.bat [--install] [--port 8000]
set "DO_INSTALL=0"
set "PORT=8000"
for %%A in (%*) do (
    if /I "%%A"=="--install" set "DO_INSTALL=1"
    for /f "tokens=1,2 delims==" %%K in ("%%A") do if /I "%%K"=="--port" set "PORT=%%L"
)

if not exist backend (echo Error: backend directory missing & exit /b 1)
if not exist frontend (echo Warning: frontend directory missing - continuing)

where python >nul 2>&1 || (echo Error: Python not found & exit /b 1)

if not exist .env (
    echo Creating .env template (edit GEMINI_API_KEY before real use)...
    (echo GEMINI_API_KEY=your_gemini_api_key_here)> .env
)

set "GEMINI_API_KEY="
for /f "usebackq tokens=1* delims==" %%A in (".env") do if /I "%%A"=="GEMINI_API_KEY" set "GEMINI_API_KEY=%%B"
if not defined GEMINI_API_KEY (
    echo Warning: GEMINI_API_KEY not set. Some features may fail.
) else if /I "%GEMINI_API_KEY:~0,5%"=="your_" (
    echo Warning: GEMINI_API_KEY placeholder detected. Set a real key for image generation.
) else (
    echo GEMINI_API_KEY loaded.
)

if %DO_INSTALL%==1 (
    if not exist backend\requirements.txt (
        echo backend\requirements.txt missing. Creating minimal list...
        echo fastapi> backend\requirements.txt
        echo uvicorn>> backend\requirements.txt
        echo pydantic>> backend\requirements.txt
        echo google-genai>> backend\requirements.txt
        echo python-multipart>> backend\requirements.txt
        echo python-dotenv>> backend\requirements.txt
        echo Pillow>> backend\requirements.txt
        echo httpx>> backend\requirements.txt
    )
    echo Installing dependencies...
    python -m pip install -r backend\requirements.txt || (echo Install failed & exit /b 1)
)

if not exist backend\main.py (
    echo Error: backend\main.py not found. Ensure backend code is present.
    exit /b 1
)

echo Starting server on port %PORT% (Ctrl+C to stop)...
python -m uvicorn backend.main:app --host 0.0.0.0 --port %PORT% --reload

echo Server stopped.
endlocal
exit /b 0
