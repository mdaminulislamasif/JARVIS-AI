@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Starting JARVIS Cyberpunk Live Wallpaper...

if exist "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" (
    start "" "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" "%~dp0jarvis_live_wallpaper.py"
) else (
    where pyw >nul 2>&1 && (
        start "" pyw -3 "%~dp0jarvis_live_wallpaper.py"
    ) || (
        python "%~dp0jarvis_live_wallpaper.py"
    )
)
