@echo off
chcp 65001 >nul
cd /d "%~dp0"
title LUMEN Django Store
if not exist ".venv\Scripts\python.exe" (
 echo Run setup-windows.bat first.
 pause
 exit /b 1
)
if not exist ".env" (
 echo Run setup-windows.bat to create configuration first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" manage.py check
if errorlevel 1 (pause & exit /b 1)
start "" /min cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8000/"
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000
pause
