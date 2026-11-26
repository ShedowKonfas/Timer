@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "PY=%~dp0venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

if not exist "%~dp0venv\Scripts\pyinstaller.exe" (
    echo Установка PyInstaller...
    "%PY%" -m pip install pyinstaller
    if errorlevel 1 goto :fail
)

echo Сборка Timer.exe ...
"%PY%" -m PyInstaller --noconfirm --clean --onefile --windowed --name Timer ^
    --icon=icon.ico --add-data "icon.ico;." ^
    --hidden-import=keyboard ^
    --hidden-import=pystray ^
    --hidden-import=pystray._win32 ^
    --hidden-import=PIL.Image ^
    --hidden-import=PIL.ImageDraw ^
    --hidden-import=winotify ^
    main.py
if errorlevel 1 goto :fail

echo Готово: %~dp0dist\Timer.exe
exit /b 0

:fail
echo Сборка не удалась.
if "%~1"=="" pause
exit /b 1
