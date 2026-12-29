@echo off
cd /d "%~dp0"
set "PYTHON=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if exist "%PYTHON%" (
  "%PYTHON%" first_sale.py
) else (
  py -3.13 first_sale.py
)
if errorlevel 1 echo Read the troubleshooting section in the roadmap.
pause
