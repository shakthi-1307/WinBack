@echo off
rem Starts WinBack on Windows. Needs Python 3.11 or newer.
cd /d "%~dp0"
if not exist venv\Scripts\python.exe (
  echo First start: installing. This takes a minute.
  python -m venv venv || goto failed
)
venv\Scripts\python -m pip install -q -r requirements.txt || goto failed
echo.
echo WinBack is starting. Open http://127.0.0.1:8000 in your browser.
echo Press Ctrl+C here to stop it.
venv\Scripts\python -m uvicorn backend.api.app:app --port 8000
goto :eof
:failed
echo Something went wrong. Check that Python 3.11 or newer is installed.
pause
