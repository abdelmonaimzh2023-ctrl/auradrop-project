@echo off
title AuraDrop Pro - Windows Updater
echo ==========================================
echo   AuraDrop Pro - Update Windows App
echo ==========================================

set "PROJ_DIR=%~dp0"
if "%PROJ_DIR:~-1%"=="\" set "PROJ_DIR=%PROJ_DIR:~0,-1%"
set "ZIP_PATH=%~1"

if "%ZIP_PATH%"=="" (
    if exist "%USERPROFILE%\Downloads\AuraDrop-Project-AllDevices.zip" (
        set "ZIP_PATH=%USERPROFILE%\Downloads\AuraDrop-Project-AllDevices.zip"
    )
)

if "%ZIP_PATH%"=="" (
    set /p ZIP_PATH="Enter full path to AuraDrop-Project-AllDevices.zip: "
)

if not exist "%ZIP_PATH%" (
    echo [!] ZIP file not found: %ZIP_PATH%
    pause
    exit /b 1
)

echo [*] Stopping running AuraDrop server...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*AuraDrop*server.py*' -or $_.Name -eq 'AuraDrop.exe' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"

echo [*] Extracting update (preserving your shared files and settings)...
set "TMP_EXT=%TEMP%\auradrop_update_%RANDOM%"
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "Expand-Archive -LiteralPath '%ZIP_PATH%' -DestinationPath '%TMP_EXT%' -Force"

if exist "%TMP_EXT%\auradrop-project\windows-desktop" (
    xcopy "%TMP_EXT%\auradrop-project\windows-desktop\*" "%PROJ_DIR%\" /E /Y /I >nul
    echo [+] Files updated successfully.
) else (
    echo [!] Invalid archive structure.
    rmdir /s /q "%TMP_EXT%" >nul 2>nul
    pause
    exit /b 1
)

rmdir /s /q "%TMP_EXT%" >nul 2>nul
echo [*] Refreshing shortcuts and icon...
call "%PROJ_DIR%\install_windows.bat"
