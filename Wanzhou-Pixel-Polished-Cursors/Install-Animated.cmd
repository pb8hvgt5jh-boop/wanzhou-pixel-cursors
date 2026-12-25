@echo off
setlocal
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Apply.ps1" -Mode Dynamic
if errorlevel 1 echo Operation stopped. If there was a loading error, send Compatibility-Report.txt from the extracted folder.
pause
