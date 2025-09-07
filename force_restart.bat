@echo off
echo ========================================
echo  Force Restart Navigate the Slip Server
echo ========================================
echo.
echo Killing any existing Python processes...
taskkill /F /IM python.exe 2>NUL
taskkill /F /IM python3.exe 2>NUL
taskkill /F /IM uvicorn.exe 2>NUL
timeout /t 2 /nobreak >NUL

echo Clearing Python cache...
del /S /Q backend\__pycache__\*.* 2>NUL
rmdir /S /Q backend\__pycache__ 2>NUL

echo Starting fresh server...
cd backend
python main.py