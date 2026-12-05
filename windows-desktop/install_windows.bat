@echo off
title AuraDrop Pro - Windows Setup
echo ==========================================
echo   AuraDrop Pro Windows First-Time Setup
echo ==========================================

set "PROJ_DIR=%~dp0"
if "%PROJ_DIR:~-1%"=="\" set "PROJ_DIR=%PROJ_DIR:~0,-1%"

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [!] Python 3 not found. Please install Python 3 from python.org and check "Add Python to PATH".
    pause
    exit /b 1
)

if not exist "%USERPROFILE%\AuraDrop_Shared" mkdir "%USERPROFILE%\AuraDrop_Shared"

echo [*] Creating Desktop and Start Menu App Shortcuts...
set "VBS_TMP=%TEMP%\auradrop_mkshortcut.vbs"
> "%VBS_TMP%" echo Set Wsh = CreateObject("WScript.Shell")
>> "%VBS_TMP%" echo desk = Wsh.SpecialFolders("Desktop")
>> "%VBS_TMP%" echo prog = Wsh.SpecialFolders("Programs")
>> "%VBS_TMP%" echo For Each d In Array(desk, prog)
>> "%VBS_TMP%" echo   Set sc = Wsh.CreateShortcut(d ^& "\AuraDrop Pro.lnk")
>> "%VBS_TMP%" echo   sc.TargetPath = "wscript.exe"
>> "%VBS_TMP%" echo   sc.Arguments = """%PROJ_DIR%\launch_windows.vbs"""
>> "%VBS_TMP%" echo   sc.WorkingDirectory = "%PROJ_DIR%"
>> "%VBS_TMP%" echo   sc.IconLocation = "%PROJ_DIR%\web\assets\icons\auradrop.ico, 0"
>> "%VBS_TMP%" echo   sc.Description = "AuraDrop Pro Local Sharing Hub"
>> "%VBS_TMP%" echo   sc.Save
>> "%VBS_TMP%" echo Next
cscript //nologo "%VBS_TMP%"
del "%VBS_TMP%" >nul 2>nul

echo.
findstr /C:"wse.monaim" "%SystemRoot%\System32\drivers\etc\hosts" >nul 2>nul || (echo 127.0.0.1 wse.monaim>> "%SystemRoot%\System32\drivers\etc\hosts" 2>nul)
echo [OK] Installed! Local domain: http://wse.monaim:8095 Double-click "AuraDrop Pro" on your Desktop to launch.
echo [TIP] To build a standalone AuraDrop.exe binary, run: build_exe.bat
pause
