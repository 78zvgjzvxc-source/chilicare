@echo off
title ChiliCare - Chili Disease Expert System
cd /d "%~dp0"

echo =====================================================
echo    ChiliCare  -  starting up
echo =====================================================
echo.

REM --- 1) Check that Python is installed ---------------------------------
where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python was not found.
  echo.
  echo   Install Python 3.10 or newer from:
  echo       https://www.python.org/downloads/
  echo   During install, TICK the box "Add python.exe to PATH".
  echo.
  pause
  exit /b 1
)

REM --- 2) Create the virtual environment on first run -------------------
if not exist "venv\Scripts\python.exe" (
  echo [SETUP] Creating virtual environment (first run only)...
  python -m venv venv
)

REM --- 3) Install the required packages on first run -------------------
if not exist "venv\.deps_installed" (
  echo [SETUP] Installing required packages (first run only, please wait)...
  venv\Scripts\python.exe -m pip install --upgrade pip
  venv\Scripts\python.exe -m pip install -r requirements.txt
  if errorlevel 1 (
    echo.
    echo [ERROR] Could not install the packages.
    echo   If you COPIED this folder from another computer, delete the
    echo   "venv" folder, then double-click start.bat again.
    echo.
    pause
    exit /b 1
  )
  echo done> "venv\.deps_installed"
)

echo.
echo =====================================================
echo   IMPORTANT: start MySQL in XAMPP BEFORE continuing
echo   (Open XAMPP Control Panel - click Start next to MySQL)
echo =====================================================
echo.

REM --- 4) Open the browser a few seconds after the server starts -------
start "" /b cmd /c "timeout /t 4 >nul & start http://127.0.0.1:5000"

echo Starting the ChiliCare server...
echo Your browser will open at  http://127.0.0.1:5000
echo (If it shows an error, wait 2 seconds and refresh.)
echo.
echo Keep this window OPEN while using ChiliCare.
echo To stop the system, close this window or press Ctrl+C.
echo.

venv\Scripts\python.exe app.py

echo.
echo The ChiliCare server has stopped.
pause
