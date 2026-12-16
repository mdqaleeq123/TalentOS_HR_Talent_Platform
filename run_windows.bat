@echo off
setlocal
cd /d "%~dp0"
echo.
echo ================================================
echo     TalentOS - AI HR ^& Talent Platform
echo ================================================
echo.
where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (set "PY=py -3") else (set "PY=python")
if not exist ".venv\Scripts\python.exe" (
  echo Creating Python environment...
  %PY% -m venv .venv
  if errorlevel 1 goto FAILED
)
call ".venv\Scripts\activate.bat"
echo Installing application requirements...
python -m pip install -r requirements.txt
if errorlevel 1 goto FAILED
echo.
echo Open this address in your browser:
echo.
echo     http://127.0.0.1:8000
 echo.
echo Default admin: admin@talentos.demo
echo Demo password: Demo2026!
echo.
echo Press Ctrl+C to stop the server.
python -m uvicorn server:app --host 127.0.0.1 --port 8000
pause
exit /b 0
:FAILED
echo.
echo ERROR: Python 3.10+ and internet access are needed for first setup.
pause
exit /b 1
