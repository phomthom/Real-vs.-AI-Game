@echo off
title Real vs AI - Leonardo Local Proxy
cd /d "%~dp0"

echo ==============================================
echo REAL VS AI - LEONARDO LOCAL PROXY
echo ==============================================
echo.
echo This fixes browser Failed to fetch / CORS issues.
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo Python was not found.
    echo Install Python 3.10+ from https://www.python.org/downloads/
    echo Make sure "Add Python to PATH" is checked.
    pause
    exit /b
)

echo Using Python:
python -c "import sys; print(sys.executable)"

echo.
echo Installing/checking required Python packages into THIS Python...
python -m pip install --user --upgrade flask flask-cors pillow requests

echo.
echo Verifying packages...
python -c "import flask, flask_cors, PIL, requests; print('All packages loaded successfully.')"
if errorlevel 1 (
    echo.
    echo Package verification failed.
    echo Try running this manually:
    echo python -m pip install --user flask flask-cors pillow requests
    pause
    exit /b
)

echo.
echo Starting game server...
python leonardo_game_launcher.py

pause
