@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title AI Product Intelligence Platform

echo ================================================
echo   AI Product Intelligence Platform - Portfolio
echo ================================================
echo.

REM Use the 'python' command directly. The Windows 'py' launcher is optional
REM and may not be installed on every machine.
if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Checking Python installation...
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python command was not found.
        echo Open Command Prompt and check: python --version
        echo If Python is installed, make sure it was added to PATH, then reopen this window.
        pause
        exit /b 1
    )

    python --version
    if errorlevel 1 (
        echo Python could not be started. Please check your Python installation and PATH.
        pause
        exit /b 1
    )

    echo [1/3] Creating a local Python environment...
    python -m venv .venv
    if errorlevel 1 (
        echo Failed to create the Python environment using 'python'.
        echo Try running: python -m venv .venv
        pause
        exit /b 1
    )
)

set "PYTHON_EXE=%CD%\.venv\Scripts\python.exe"
if not exist "%PYTHON_EXE%" (
    echo The local Python environment was not created correctly.
    pause
    exit /b 1
)

echo.
echo [2/3] Installing / checking required packages...
"%PYTHON_EXE%" -m pip install --upgrade pip
if errorlevel 1 (
    echo Could not upgrade pip. Continuing with the existing pip version...
)
"%PYTHON_EXE%" -m pip install -r requirements.txt
if errorlevel 1 (
    echo Package installation failed. Check your internet connection and try again.
    pause
    exit /b 1
)

echo.
echo [3/3] Starting the website...
echo Keep this window open while using the website.
echo Open http://localhost:8501 if the browser does not open automatically.
echo.
"%PYTHON_EXE%" -m streamlit run app.py
if errorlevel 1 (
    echo The website stopped with an error. Read the message above.
    pause
)
endlocal
