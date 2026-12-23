@echo off
setlocal EnableDelayedExpansion
title Synced MV GUI - Uninstall
echo ============================================================
echo   Synced MV GUI uninstaller
echo ============================================================
echo.

set "DEFAULTDIR=D:\mv_work"
if not exist "D:\" set "DEFAULTDIR=%LOCALAPPDATA%\SyncedMVWork"
set /p "TARGET=Installed folder [%DEFAULTDIR%]: "
if "!TARGET!"=="" set "TARGET=!DEFAULTDIR!"

if not exist "!TARGET!" (
  echo [OK] !TARGET! does not exist - nothing to remove.
  pause
  exit /b 0
)

echo.
echo --- Removing desktop shortcuts ---
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$d=(Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders' -Name 'Desktop').Desktop;" ^
  "$d=[Environment]::ExpandEnvironmentVariables($d);" ^
  "if (-not (Test-Path $d)) { $d=(New-Object -ComObject WScript.Shell).GetSpecialFolder('Desktop').Path };" ^
  "foreach ($n in 'Synced MV GUI','Make Synced MV (Pick)') { $p=Join-Path $d ($n+'.lnk'); if (Test-Path $p) { Remove-Item $p; Write-Host ('Removed ' + $p) } }"

echo.
set /p "KEEP=Remove folder !TARGET? Rendered videos in its 'output' subfolder will be deleted. [Y/N]: "
if /i "!KEEP!"=="Y" (
  rmdir /s /q "!TARGET!"
  echo [OK] Removed !TARGET!
) else (
  echo [OK] Kept !TARGET! (shortcuts removed)
)
echo.
echo Uninstall complete.
pause