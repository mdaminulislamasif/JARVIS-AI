@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Launching JARVIS Alien-Tech Game Bar HUD...

if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    start "" "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" "%~dp0jarvis_alien_gamebar.py"
) else (
    where py >nul 2>&1 && (
        start "" pyw -3 "%~dp0jarvis_alien_gamebar.py"
    ) || (
        python "%~dp0jarvis_alien_gamebar.py"
    )
)
