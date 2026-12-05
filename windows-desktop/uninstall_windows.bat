@echo off
title AuraDrop Pro - Windows Uninstaller
echo ==========================================
echo   AuraDrop Pro - Uninstall Everything
echo ==========================================

echo [*] Stopping running AuraDrop processes...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*AuraDrop*server.py*' -or $_.Name -eq 'AuraDrop.exe' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"

echo [*] Removing Desktop and Start Menu shortcuts...
set "VBS_TMP=%TEMP%\auradrop_rmshortcut.vbs"
> "%VBS_TMP%" echo Set Wsh = CreateObject("WScript.Shell")
>> "%VBS_TMP%" echo Set fso = CreateObject("Scripting.FileSystemObject")
>> "%VBS_TMP%" echo desk = Wsh.SpecialFolders("Desktop") ^& "\AuraDrop Pro.lnk"
>> "%VBS_TMP%" echo prog = Wsh.SpecialFolders("Programs") ^& "\AuraDrop Pro.lnk"
>> "%VBS_TMP%" echo If fso.FileExists(desk) Then fso.DeleteFile desk, True
>> "%VBS_TMP%" echo If fso.FileExists(prog) Then fso.DeleteFile prog, True
cscript //nologo "%VBS_TMP%"
del "%VBS_TMP%" >nul 2>nul

set "PROJ_DIR=%~dp0"
if "%PROJ_DIR:~-1%"=="\" set "PROJ_DIR=%PROJ_DIR:~0,-1%"
if exist "%PROJ_DIR%\.auradrop_data" rmdir /s /q "%PROJ_DIR%\.auradrop_data"

echo.
set /p DEL_SHARED="Delete %USERPROFILE%\AuraDrop_Shared folder too? (y/N): "
if /i "%DEL_SHARED%"=="y" (
    if exist "%USERPROFILE%\AuraDrop_Shared" rmdir /s /q "%USERPROFILE%\AuraDrop_Shared"
    echo [+] Removed AuraDrop_Shared.
)

echo.
echo [OK] AuraDrop Pro has been uninstalled from Windows.
pause
