@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Environment not found. Run setup_windows.bat first.
  call setup_windows.bat
  if errorlevel 1 goto error
)
call .venv\Scripts\activate.bat
python app.py
if errorlevel 1 echo Khaled AI exited with an error. Review the messages above.
pause
exit /b %errorlevel%
:error
echo Setup failed. Install Python 3.11 (64-bit) and enable Add Python to PATH.
pause
exit /b 1
