@echo off
title AuraDrop Pro - Build Standalone EXE
echo ==========================================
echo   Building AuraDrop.exe via PyInstaller
echo ==========================================

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [!] Python 3 is required.
    pause
    exit /b 1
)

taskkill /f /im AuraDrop.exe >nul 2>nul
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

python -m pip install --upgrade pyinstaller
python -m PyInstaller --clean --onefile --noconsole --name "AuraDrop" --icon="web\assets\icons\auradrop.ico" ^
  --add-data "web;web" ^
  --add-data "auradrop_extras.py;." --add-data "native;native" ^
  server.py

echo.
echo [OK] Standalone executable created at: dist\AuraDrop.exe
pause
