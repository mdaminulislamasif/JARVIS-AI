@echo off
chcp 65001 >nul
cd /d "%~dp0"

REM Stop any previous live wallpaper instance cleanly
if exist "%~dp0live_wallpaper.pid" (
    set /p OLD_PID=<"%~dp0live_wallpaper.pid"
    taskkill /PID %OLD_PID% /F >nul 2>&1
    del /q "%~dp0live_wallpaper.pid" >nul 2>&1
)
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*jarvis_live_wallpaper.py*' -or $_.CommandLine -like '*jarvis_desktop_live.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"

echo Starting JARVIS Live Desktop (Blinking Yellow Face + Live CPU/RAM HUD)...
if exist "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" (
    start "" "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" "%~dp0jarvis_desktop_live.py"
) else (
    where pyw >nul 2>&1 && (
        start "" pyw -3 "%~dp0jarvis_desktop_live.py"
    ) || (
        python "%~dp0jarvis_desktop_live.py"
    )
)
