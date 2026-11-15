@echo off
call "%~dp0venv\Scripts\activate.bat"
python "%~dp0main.py"
if errorlevel 1 pause
