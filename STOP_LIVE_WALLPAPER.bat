@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Stopping JARVIS Live Desktop...

if exist "%~dp0live_wallpaper.pid" (
    set /p WP_PID=<"%~dp0live_wallpaper.pid"
    taskkill /PID %WP_PID% /F >nul 2>&1
    del /q "%~dp0live_wallpaper.pid" >nul 2>&1
)

powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*jarvis_live_wallpaper.py*' -or $_.CommandLine -like '*jarvis_desktop_live.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
echo [OK] JARVIS Live Desktop stopped.
timeout /t 2 >nul
