@echo off
chcp 65001 >nul
title JARVIS — Build .exe (PyInstaller)
color 0A
echo.
echo  ============================================================
echo   JARVIS AI — PyInstaller EXE Builder
echo   This will create: dist\JARVIS.exe
echo  ============================================================
echo.

REM ── 1. Find Python ──────────────────────────────────────────
set PYTHON=C:\Users\ASIF\AppData\Local\Programs\Python\Python312\python.exe
if not exist "%PYTHON%" (
    echo [!] Python 312 not found at default path.
    echo     Trying 'python' from PATH...
    set PYTHON=python
)
echo [OK] Python: %PYTHON%

REM ── 2. Install / upgrade PyInstaller ───────────────────────
echo.
echo [*] Installing PyInstaller...
"%PYTHON%" -m pip install --upgrade pyinstaller --quiet
echo [OK] PyInstaller ready.

REM ── 3. Install any missing deps ────────────────────────────
echo.
echo [*] Installing JARVIS dependencies...
"%PYTHON%" -m pip install --quiet ^
    customtkinter panda3d panda3d-gltf pillow psutil pyautogui ^
    speechrecognition pyttsx3 edge-tts playsound googletrans ^
    google-generativeai anthropic openai groq cohere mistralai ^
    requests pywin32

echo [OK] Dependencies done.

REM ── 4. Build the exe ───────────────────────────────────────
echo.
echo [*] Building JARVIS.exe — this takes 2-5 minutes...
echo.

"%PYTHON%" -m PyInstaller ^
    --noconfirm ^
    --onefile ^
    --windowed ^
    --name "JARVIS" ^
    --icon "jarvis_icon.ico" ^
    --add-data "jarvis_face.glb;." ^
    --add-data "jarvis_icon.ico;." ^
    --add-data "core;core" ^
    --add-data "engine;engine" ^
    --hidden-import "customtkinter" ^
    --hidden-import "panda3d.core" ^
    --hidden-import "PIL._tkinter_finder" ^
    --hidden-import "speech_recognition" ^
    --hidden-import "pyttsx3.drivers" ^
    --hidden-import "pyttsx3.drivers.sapi5" ^
    --hidden-import "edge_tts" ^
    --hidden-import "googletrans" ^
    --hidden-import "google.generativeai" ^
    --hidden-import "anthropic" ^
    --hidden-import "openai" ^
    --hidden-import "groq" ^
    --hidden-import "cohere" ^
    --hidden-import "win32api" ^
    --hidden-import "win32con" ^
    --collect-all "customtkinter" ^
    --collect-all "panda3d" ^
    START_JARVIS.py

echo.
if exist "dist\JARVIS.exe" (
    echo  ============================================================
    echo   [SUCCESS] dist\JARVIS.exe is ready!
    echo   Size:
    for %%F in ("dist\JARVIS.exe") do echo     %%~zF bytes
    echo  ============================================================
    echo.
    echo  Next step: upload dist\JARVIS.exe to GitHub Releases:
    echo    1. Go to github.com/mdaminulislamasif/JARVIS-AI/releases/new
    echo    2. Tag: v1.0-exe
    echo    3. Upload: dist\JARVIS.exe
    echo    4. Copy the download link and paste in OmniWork site.
) else (
    echo  [FAILED] Build failed — see build errors above.
    echo  Common fixes:
    echo    - Run as Administrator
    echo    - Check all imports are installed
    echo    - Try: python -m PyInstaller --debug=all START_JARVIS.py
)
echo.
pause
