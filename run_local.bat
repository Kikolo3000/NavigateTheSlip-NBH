@echo off
setlocal ENABLEDELAYEDEXPANSION

echo ========================================
echo   Navigate the Slip - Local Runner
echo ========================================
echo.
echo Usage: run_local.bat [--install] [--port=8000] [--venv] [--no-reload] [--debug-env]
echo.
@echo off
setlocal ENABLEDELAYEDEXPANSION

REM ================= Banner =================
echo ========================================
echo   Navigate the Slip - Local Runner
echo ========================================
echo Usage: run_local.bat [--install] [--port=8000] [--venv] [--no-reload] [--debug-env]
echo.

REM ============== Defaults ==================
set DO_INSTALL=0
set PORT=8000
set USE_VENV=0
set RELOAD=1
set DEBUG_ENV=0

REM ============== Arg Parsing ===============
:arg_loop
if "%~1"=="" goto args_done
if /I "%~1"=="--install"   (set DO_INSTALL=1 & shift & goto arg_loop)
if /I "%~1"=="--venv"      (set USE_VENV=1 & shift & goto arg_loop)
if /I "%~1"=="--no-reload" (set RELOAD=0 & shift & goto arg_loop)
if /I "%~1"=="--debug-env" (set DEBUG_ENV=1 & shift & goto arg_loop)
if /I "%~1:~0,7%"=="--port=" (set PORT=%~1:~7% & shift & goto arg_loop)
shift
goto arg_loop
:args_done

REM ============== Pre-flight =================
if not exist backend (echo [ERROR] backend directory missing & exit /b 1)
where python >nul 2>&1 || (echo [ERROR] Python not found & exit /b 1)

REM ============== Optional Venv ==============
if %USE_VENV%==1 (
    if not exist .venv (
        echo [INFO ] Creating venv .venv
        python -m venv .venv || (echo [ERROR] Failed creating venv & exit /b 1)
    )
    call .venv\Scripts\activate.bat || (echo [ERROR] Failed activating venv & exit /b 1)
    echo [INFO ] Using virtual environment
)

REM ============== .env & Key =================
if not exist .env (
    echo [INFO ] Creating .env template
    (echo GEMINI_API_KEY=your_gemini_api_key_here)> .env
)
set GEMINI_API_KEY=
for /f "usebackq eol=# tokens=1,* delims==" %%A in (".env") do (
    if /I "%%A"=="GEMINI_API_KEY" set GEMINI_API_KEY=%%B
)
REM Strip quotes
if defined GEMINI_API_KEY if "%GEMINI_API_KEY:~0,1%"=="\"" set GEMINI_API_KEY=%GEMINI_API_KEY:~1%
if defined GEMINI_API_KEY if "%GEMINI_API_KEY:~-1%"=="\"" set GEMINI_API_KEY=%GEMINI_API_KEY:~0,-1%

if not defined GEMINI_API_KEY (
    echo [WARN ] GEMINI_API_KEY not set (fallback mode)
) else if /I "%GEMINI_API_KEY:~0,5%"=="your_" (
    echo [WARN ] GEMINI_API_KEY placeholder detected
) else (
    echo [INFO ] GEMINI_API_KEY detected
)
if %DEBUG_ENV%==1 if defined GEMINI_API_KEY (
    set MASK=%GEMINI_API_KEY:~0,8%********
    echo [DEBUG] GEMINI_API_KEY=%MASK%
)

REM ============== Install Deps ===============
if %DO_INSTALL%==1 (
    if not exist backend\requirements.txt (
        echo [INFO ] Creating backend\requirements.txt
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
    python -m pip install -r backend\requirements.txt || (echo [ERROR] Install failed & exit /b 1)
)

REM ============== Dependency Sanity ===========
python -c "import fastapi,uvicorn,google.genai" >nul 2>&1 || (
    echo [ERROR] Dependencies missing. Re-run with --install & exit /b 1
)

if not exist backend\main.py (echo [ERROR] backend\main.py missing & exit /b 1)

REM ============== Launch ======================
set CMD=python -m uvicorn backend.main:app --host 0.0.0.0 --port %PORT%
if %RELOAD%==1 set CMD=%CMD% --reload

echo [INFO ] Port=%PORT% Reload=%RELOAD% Install=%DO_INSTALL% Venv=%USE_VENV%
echo [INFO ] Starting server (Ctrl+C to stop)...
%CMD%
set EXIT_CODE=%ERRORLEVEL%
if not %EXIT_CODE%==0 echo [ERROR] Uvicorn exited code %EXIT_CODE%
echo [INFO ] Server stopped.
endlocal
exit /b 0
echo [INFO ] Reload=%RELOAD%  Install=%DO_INSTALL%  Venv=%USE_VENV%  Port=%PORT%
echo.
%UVICORN_CMD%
set EXIT_CODE=%ERRORLEVEL%

if not %EXIT_CODE%==0 (
    echo.
    echo [ERROR] Uvicorn exited with code %EXIT_CODE%
    echo         Common causes:
    echo          * Invalid or missing GEMINI_API_KEY (non-fatal, should not crash)
    echo          * Syntax error introduced in backend code
    echo          * Port %PORT% already in use
    echo.
    echo Tips:
    echo   run_local.bat --install --port=%PORT%
    echo   run_local.bat --port=8001
)

echo.
echo [INFO ] Server stopped.
endlocal
exit /b 0
