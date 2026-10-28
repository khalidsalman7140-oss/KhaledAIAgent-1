@echo off
setlocal
cd /d "%~dp0"
py -3.11 --version >nul 2>&1
if errorlevel 1 (
  echo Python 3.11 is required for the optional voice/camera stack.
  echo Install 64-bit Python 3.11 and enable Add Python to PATH, then retry.
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe py -3.11 -m venv .venv
if errorlevel 1 exit /b 1
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
if errorlevel 1 exit /b 1
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo One or more optional hardware libraries failed to install.
  echo Check the error above; basic GUI and non-hardware tools may still work.
)
if not exist .env copy .env.example .env
if not exist logs mkdir logs
if not exist data mkdir data
if not exist workspace mkdir workspace
if not exist media mkdir media
if not exist inbox mkdir inbox
echo Setup finished. Edit .env only if you need model or Telegram connectivity.
pause
