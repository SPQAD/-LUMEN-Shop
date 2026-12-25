@echo off
chcp 65001 >nul
cd /d "%~dp0"
title LUMEN Django - Setup
echo [1/5] Checking Python 3.12...
py -3.12 --version
if errorlevel 1 (
 echo Install Python 3.12 x64 first, including the Python launcher.
 pause
 exit /b 1
)
echo [2/5] Creating a new virtual environment...
if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv
if errorlevel 1 goto fail
echo [3/5] Installing dependencies...
".venv\Scripts\python.exe" -m pip install --prefer-binary -r requirements.txt
if errorlevel 1 goto fail
echo [4/5] Configuring database...
".venv\Scripts\python.exe" configure.py
if errorlevel 1 goto fail
".venv\Scripts\python.exe" manage.py migrate
if errorlevel 1 goto fail
".venv\Scripts\python.exe" manage.py seed_demo
if errorlevel 1 goto fail
echo [5/5] Create your administrator account.
echo If an administrator already exists, press Ctrl+C, then run start-windows.bat.
".venv\Scripts\python.exe" manage.py createsuperuser
if errorlevel 1 goto fail
echo Setup complete. Double-click start-windows.bat next time.
pause
exit /b 0
:fail
echo Setup stopped. Read the error above and the README.md.
pause
exit /b 1
