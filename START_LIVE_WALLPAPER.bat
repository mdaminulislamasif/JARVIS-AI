@echo off
chcp 65001 >nul
cd /d "%~dp0"

REM 1. Stop any old WorkerW wallpaper process so icons & right-click stay 100% normal
if exist "%~dp0live_wallpaper.pid" (
    set /p OLD_PID=<"%~dp0live_wallpaper.pid"
    taskkill /PID %OLD_PID% /F >nul 2>&1
    del /q "%~dp0live_wallpaper.pid" >nul 2>&1
)
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*jarvis_live_wallpaper.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"

REM 2. Apply crisp 1080p Yellow-Face JARVIS wallpaper natively (100% safe on Windows 11 24H2/25H2!)
powershell -NoProfile -Command "Add-Type -TypeDefinition 'using System; using System.Runtime.InteropServices; public class WP { [DllImport(\"user32.dll\", CharSet=CharSet.Auto)] public static extern int SystemParametersInfo(int uAction, int uParam, string lpvParam, int fuWinIni); }'; [WP]::SystemParametersInfo(20, 0, '%~dp0jarvis_yellow_wallpaper.png', 3)"

echo.
echo [OK] JARVIS Yellow-Face 1080p Wallpaper applied natively (icons & right-click 100%% safe)!
echo [INFO] For GPU Live Video Wallpaper on Windows 11 (build 26300+), import:
echo        %~dp0jarvis_yellow_face_live.mp4
echo        into Lively Wallpaper (free on Microsoft Store).
echo.
timeout /t 4 >nul
