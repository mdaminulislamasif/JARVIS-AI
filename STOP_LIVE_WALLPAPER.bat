@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "%~dp0live_wallpaper.pid" (
    set /p WP_PID=<"%~dp0live_wallpaper.pid"
    taskkill /PID %WP_PID% /F >nul 2>&1
    del /q "%~dp0live_wallpaper.pid" >nul 2>&1
    echo [OK] JARVIS Live Wallpaper stopped.
) else (
    echo [INFO] Live Wallpaper PID file not found.
)
timeout /t 2 >nul
