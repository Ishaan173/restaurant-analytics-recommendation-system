@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" -m venv .venv
  ) else (
    py -3.13 -m venv .venv
  )
)
if errorlevel 1 goto problem
if not exist ".venv\ready.txt" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto problem
  echo Ready > .venv\ready.txt
)
echo Starting Restaurant Lab...
".venv\Scripts\python.exe" launch.py
if not errorlevel 1 exit /b 0
:problem
echo Check the roadmap for help. Keep this window open to read the error.
pause
