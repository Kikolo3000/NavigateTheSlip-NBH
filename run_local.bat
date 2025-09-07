@echo off
setlocal ENABLEDELAYEDEXPANSION

echo ========================================
echo   Navigate the Slip - Local Runner
echo ========================================
echo.
echo Usage: run_local.bat [--install] [--port=8000] [--venv] [--no-reload]
echo.

REM ----------------------------
REM Parse arguments
REM ----------------------------
set "DO_INSTALL=0"
set "PORT=8000"
set "USE_VENV=0"
set "RELOAD=1"
set "DEBUG_ENV=0"
for %%A in (%*) do (
    if /I "%%~A"=="--install" set "DO_INSTALL=1"
    if /I "%%~A"=="--venv" set "USE_VENV=1"
    if /I "%%~A"=="--no-reload" set "RELOAD=0"
    if /I "%%~A"=="--debug-env" set "DEBUG_ENV=1"
    echo %%~A | findstr /I /B /C:"--port=" >nul 2>&1 && (
         for /f "tokens=2 delims==" %%P in ("%%~A") do set "PORT=%%P"
    )
)

REM ----------------------------
REM Pre-flight checks
REM ----------------------------
if not exist backend (echo [ERROR] backend directory missing & exit /b 1)
if not exist frontend (echo [WARN ] frontend directory missing - continuing)

where python >nul 2>&1 || (echo [ERROR] Python not found in PATH & exit /b 1)

REM ----------------------------
REM Virtual environment (optional)
REM ----------------------------
if %USE_VENV%==1 (
    if not exist .venv (
         echo [INFO ] Creating virtual environment .venv
         python -m venv .venv || (echo [ERROR] Failed creating venv & exit /b 1)
    )
    call .venv\Scripts\activate.bat || (echo [ERROR] Failed activating venv & exit /b 1)
    echo [INFO ] Using virtual environment .venv
)

REM ----------------------------
REM .env handling
REM ----------------------------
if not exist .env (
    echo [INFO ] Creating .env template (edit GEMINI_API_KEY before real use)
    (echo GEMINI_API_KEY=your_gemini_api_key_here)> .env
)

set "GEMINI_API_KEY="
REM Robust parse: ignore comments and blank lines, take last occurrence
for /f "usebackq delims=" %%L in (".env") do (
    set "LINE=%%L"
    if defined LINE if not "!LINE:~0,1!"=="#" (
         for /f "tokens=1* delims==" %%K in ("!LINE!") do (
                if /I "%%K"=="GEMINI_API_KEY" set "GEMINI_API_KEY=%%L" & set "GEMINI_API_KEY=%%L" & set "GEMINI_API_KEY=%%L"
         )
    )
)
REM Extract value (strip key= prefix if still present)
if defined GEMINI_API_KEY if /I "!GEMINI_API_KEY:~0,14!"=="GEMINI_API_KEY" set "GEMINI_API_KEY=!GEMINI_API_KEY:~15!"

REM Trim surrounding quotes if user added them
if defined GEMINI_API_KEY if "!GEMINI_API_KEY:~0,1!"=="\"" set "GEMINI_API_KEY=!GEMINI_API_KEY:~1!"
if defined GEMINI_API_KEY if "!GEMINI_API_KEY:~-1!"=="\"" set "GEMINI_API_KEY=!GEMINI_API_KEY:~0,-1!"

if not defined GEMINI_API_KEY (
    echo [WARN ] GEMINI_API_KEY not set. AI generation will fallback.
) else if /I "!GEMINI_API_KEY:~0,5!"=="your_" (
    echo [WARN ] GEMINI_API_KEY placeholder detected - set a real key for full features.
) else (
    echo [INFO ] GEMINI_API_KEY detected.
)
if !DEBUG_ENV!==1 if defined GEMINI_API_KEY (
    set "_MASKED=!GEMINI_API_KEY:~0,6!********"
    echo [DEBUG] GEMINI_API_KEY value (masked): !_MASKED!
)

REM ----------------------------
REM Dependency installation
REM ----------------------------
if %DO_INSTALL%==1 (
    if not exist backend\requirements.txt (
        echo [INFO ] Creating minimal backend\requirements.txt
        > backend\requirements.txt echo fastapi
        >> backend\requirements.txt echo uvicorn
        >> backend\requirements.txt echo pydantic
        >> backend\requirements.txt echo google-genai
        >> backend\requirements.txt echo python-multipart
        >> backend\requirements.txt echo python-dotenv
        >> backend\requirements.txt echo Pillow
        >> backend\requirements.txt echo httpx
    )
    echo [INFO ] Installing dependencies...
    python -m pip install --upgrade pip >nul 2>&1
    python -m pip install -r backend\requirements.txt || (echo [ERROR] Dependency install failed & exit /b 1)
)

REM Quick import check (silent) to catch missing deps early
python -c "import importlib,sys;mods=['fastapi','uvicorn','google.genai'];[importlib.import_module(m) for m in mods]" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Required dependencies missing. Re-run with --install
    exit /b 1
)

if not exist backend\main.py (
    echo [ERROR] backend\main.py not found.
    exit /b 1
)

REM ----------------------------
REM Launch server
REM ----------------------------
set "UVICORN_CMD=python -m uvicorn backend.main:app --host 0.0.0.0 --port !PORT!"
if !RELOAD!==1 set "UVICORN_CMD=!UVICORN_CMD! --reload"

echo [INFO ] Starting server on http://localhost:!PORT!  (Ctrl+C to stop)
echo [INFO ] Reload=!RELOAD!  Install=!DO_INSTALL!  Venv=!USE_VENV!
echo.
%UVICORN_CMD%
set EXIT_CODE=%ERRORLEVEL%

if not %EXIT_CODE%==0 (
    echo.
    echo [ERROR] Uvicorn exited with code %EXIT_CODE%
    echo         Common causes:
    echo          * Invalid or missing GEMINI_API_KEY (non-fatal, should not crash)
    echo          * Syntax error introduced in backend code
    echo          * Port !PORT! already in use
    echo.
    echo Tips:
    echo   run_local.bat --install --port=!PORT!
    echo   run_local.bat --port=8001
)

echo.
echo [INFO ] Server stopped.
endlocal
exit /b 0
