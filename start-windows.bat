@echo off
rem Starts ScamTrace on this computer. Needs Python 3.12 or newer from python.org.
cd /d "%~dp0backend"
if not exist .venv (py -3 -m venv .venv || python -m venv .venv || goto nopython)
echo Getting ready. The first time can take a few minutes, please wait.
.venv\Scripts\python -m pip install -q -r requirements.txt || goto failed
echo Open http://localhost:8000  (press Ctrl+C here to stop)
start "" http://localhost:8000
.venv\Scripts\python -m uvicorn app.main:app --port 8000 --no-access-log
goto end
:nopython
echo Python was not found. Install it from https://www.python.org and tick "Add python.exe to PATH".
goto end
:failed
echo Installing failed. Check your internet connection and try again.
:end
pause
