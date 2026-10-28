@echo off
set "SHORTCUT=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Khaled AI.lnk"
if exist "%SHORTCUT%" (del "%SHORTCUT%" & echo Khaled AI auto-start removed.) else echo No Khaled AI startup shortcut found.
pause
