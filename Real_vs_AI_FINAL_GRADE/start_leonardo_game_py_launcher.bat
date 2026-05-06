@echo off
title Real vs AI - Leonardo Local Proxy - py launcher
cd /d "%~dp0"

echo ==============================================
echo REAL VS AI - LEONARDO LOCAL PROXY
echo ==============================================
echo.

py --version >nul 2>&1
if errorlevel 1 (
    echo The Windows py launcher was not found. Use start_leonardo_game.bat instead.
    pause
    exit /b
)

echo Using Python:
py -c "import sys; print(sys.executable)"

echo Installing/checking required Python packages into THIS Python...
py -m pip install --user --upgrade flask flask-cors pillow requests

echo Verifying packages...
py -c "import flask, flask_cors, PIL, requests; print('All packages loaded successfully.')"
if errorlevel 1 (
    echo Package verification failed.
    pause
    exit /b
)

echo Starting game server...
py leonardo_game_launcher.py

pause
