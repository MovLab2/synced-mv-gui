@echo off
setlocal EnableDelayedExpansion
title Synced MV GUI - Installer
echo ============================================================
echo   Synced MV GUI installer
echo   (Music Maker -^> ComfyUI synced music video tool)
echo ============================================================
echo.

set "SRC=%~dp0"
if "%SRC:~-1%"=="\" set "SRC=%SRC:~0,-1%"

set "DEFAULTDIR=D:\mv_work"
if not exist "D:\" set "DEFAULTDIR=%LOCALAPPDATA%\SyncedMVWork"
set /p "TARGET=Install location [%DEFAULTDIR%]: "
if "!TARGET!"=="" set "TARGET=!DEFAULTDIR!"

echo.
echo --- Checking prerequisites ---
set "PY=python"
where python >nul 2>nul
if errorlevel 1 (
  echo [MISSING] Python not found in PATH. Install Python 3.10+ from python.org, then re-run this installer.
  pause
  exit /b 1
)
for /f "tokens=*" %%v in ('python --version 2^>^&1') do echo [OK] %%v

where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo [WARN] ffmpeg not found in PATH. Rendering will fail until you install it:
  echo        winget install Gyan.FFmpeg
) else (
  echo [OK] ffmpeg found.
)
where ffprobe >nul 2>nul
if errorlevel 1 (
  echo [WARN] ffprobe not found in PATH (ships with ffmpeg).
) else (
  echo [OK] ffprobe found.
)

echo.
echo --- Installing files to !TARGET! ---
if not exist "!TARGET!" mkdir "!TARGET!"
if not exist "!TARGET!\output" mkdir "!TARGET!\output"

set "MISSING=0"
for %%F in (gui.py make_synced_mv.py pick_and_make_mv.py mvwork_config.py frizzy_api.json requirements.txt README.md MV_SYNC_COMPLETE_GUIDE.md COMFYUI_WORKFLOW_README.md "Synced MV GUI.bat" "Make Synced MV (Pick).bat") do (
  if exist "!SRC!\%%~F" (
    copy /y "!SRC!\%%~F" "!TARGET!\%%~F" >nul && echo [OK] %%~F
  ) else (
    echo [MISSING] %%~F not found next to installer
    set "MISSING=1"
  )
)
if "!MISSING!"=="1" (
  echo.
  echo Some files were missing from the package folder. Re-extract the zip and run install.bat again.
  pause
  exit /b 1
)

echo.
echo --- Writing configuration ---
if exist "!TARGET!\mvwork_config.json" (
  echo [OK] Existing mvwork_config.json kept (edit it to change paths).
) else (
  python -c "import sys,json,os; t=r'!TARGET!'; sys.path.insert(0,t); from mvwork_config import load; json.dump(load(), open(os.path.join(t,'mvwork_config.json'),'w',encoding='utf-8'), indent=2)" >nul 2>nul
  if exist "!TARGET!\mvwork_config.json" (
    echo [OK] mvwork_config.json created - open it in Notepad to change song/still/project folders.
  ) else (
    echo [WARN] Could not write mvwork_config.json - the app will use auto-detected defaults.
  )
)

echo.
echo --- Creating desktop shortcut ---
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$d=(Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders' -Name 'Desktop').Desktop;" ^
  "$d=[Environment]::ExpandEnvironmentVariables($d);" ^
  "if (-not (Test-Path $d)) { $d=(New-Object -ComObject WScript.Shell).GetSpecialFolder('Desktop').Path };" ^
  "$ws=New-Object -ComObject WScript.Shell;" ^
  "$s=$ws.CreateShortcut((Join-Path $d 'Synced MV GUI.lnk')); $s.TargetPath=(Join-Path '!TARGET!' 'Synced MV GUI.bat'); $s.WorkingDirectory='!TARGET!'; $s.IconLocation='C:\Windows\System32\shell32.dll,167'; $s.Save();" ^
  "$s2=$ws.CreateShortcut((Join-Path $d 'Make Synced MV (Pick).lnk')); $s2.TargetPath=(Join-Path '!TARGET!' 'Make Synced MV (Pick).bat'); $s2.WorkingDirectory='!TARGET!'; $s2.IconLocation='C:\Windows\System32\shell32.dll,167'; $s2.Save();" ^
  "Write-Host 'Shortcuts created on Desktop'"

echo.
echo --- ComfyUI check ---
curl -s -m 3 http://127.0.0.1:8188/system_stats >nul 2>nul
if errorlevel 1 (
  echo [WARN] ComfyUI not reachable at http://127.0.0.1:8188 - start ComfyUI before rendering.
) else (
  echo [OK] ComfyUI reachable.
)

echo.
echo ============================================================
echo   Install complete.
echo   Folder : !TARGET!
echo   Launch : desktop shortcut "Synced MV GUI" or "!TARGET!\Synced MV GUI.bat"
echo   GUI    : http://127.0.0.1:8765/
echo ============================================================
set /p "NOW=Launch the GUI now? [Y/N]: "
if /i "!NOW!"=="Y" start "" "!TARGET!\Synced MV GUI.bat"
pause