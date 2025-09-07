@echo off
setlocal
REM Minimal, stable Windows launcher
echo ========================================
echo   Navigate the Slip - Local Runner
echo ========================================
echo Usage: run_local.bat [--install] [--port=8000] [--no-reload]
echo.

set DO_INSTALL=0
set PORT=8000
set RELOAD=1

:args
if "%~1"=="" goto args_done
if /I "%~1"=="--install" set DO_INSTALL=1 & shift & goto args
if /I "%~1"=="--no-reload" set RELOAD=0 & shift & goto args
set ARG=%~1
if /I "%ARG:~0,7%"=="--port=" set PORT=%ARG:~7% & shift & goto args
shift
goto args
:args_done

if not exist backend (echo [ERROR] backend directory missing & exit /b 1)
where python >nul 2>&1 || (echo [ERROR] Python not found & exit /b 1)

if not exist .env (
    echo GEMINI_API_KEY=your_gemini_api_key_here> .env
    echo [INFO ] Created .env template (edit with real key)
)
set GEMINI_API_KEY=
for /f "usebackq eol=# tokens=1,* delims==" %%A in (".env") do if /I "%%A"=="GEMINI_API_KEY" set GEMINI_API_KEY=%%B
if not defined GEMINI_API_KEY (
    echo [WARN ] GEMINI_API_KEY not set (fallback behavior)
) else if /I "%GEMINI_API_KEY:~0,5%"=="your_" (
    echo [WARN ] Placeholder GEMINI_API_KEY in use
) else (
    echo [INFO ] GEMINI_API_KEY detected
)

if %DO_INSTALL%==1 (
    if not exist backend\requirements.txt (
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

python -c "import fastapi,uvicorn,google.genai" >nul 2>&1 || (echo [ERROR] Missing deps; run with --install & exit /b 1)
if not exist backend\main.py (echo [ERROR] backend\main.py missing & exit /b 1)

set CMD=python -m uvicorn backend.main:app --host 0.0.0.0 --port %PORT%
if %RELOAD%==1 set CMD=%CMD% --reload
echo [INFO ] Starting server on http://localhost:%PORT% (reload=%RELOAD%)
%CMD%
set EC=%ERRORLEVEL%
if not %EC%==0 echo [ERROR] Server exited with code %EC%
echo [INFO ] Done.
endlocal
exit /b 0
