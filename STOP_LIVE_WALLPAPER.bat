@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [1/3] Stopping JARVIS Live Wallpaper...

if exist "%~dp0live_wallpaper.pid" (
    set /p WP_PID=<"%~dp0live_wallpaper.pid"
    taskkill /PID %WP_PID% /F >nul 2>&1
    del /q "%~dp0live_wallpaper.pid" >nul 2>&1
)

powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*jarvis_live_wallpaper.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"

echo [2/3] Refreshing Windows Explorer (restoring all desktop icons & right-click)...
taskkill /f /im explorer.exe >nul 2>&1
timeout /t 1 /nobreak >nul
start explorer.exe

echo [3/3] Done! All desktop icons, apps, and right-click are restored.
timeout /t 2 >nul
