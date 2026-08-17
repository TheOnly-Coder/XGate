@echo off
title XGate Launcher
echo ========================================
echo         XGate - Game Launcher
echo ========================================
echo.

:: Check Python
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH.
    echo Please install Python 3.8+ from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)

echo Python found:
python --version
echo.

:: Check/Install pygame
python -c "import pygame" >nul 2>&1
if %errorlevel% neq 0 (
    echo Pygame not found. Installing...
    python -m pip install pygame
    if %errorlevel% neq 0 (
        echo ERROR: Failed to install pygame.
        echo Try running manually: python -m pip install pygame
        pause
        exit /b 1
    )
    echo Pygame installed successfully.
    echo.
)

echo Launching XGate...
echo.
python "%~dp0main.py"

if %errorlevel% neq 0 (
    echo.
    echo Game exited with an error. Press any key to close.
    pause
)
