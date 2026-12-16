@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 python -m venv .venv || goto fail
)
if not exist .venv\academy-installed (
 .venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
 echo installed>.venv\academy-installed
)
echo Open http://127.0.0.1:8000 in your browser.
.venv\Scripts\python.exe app.py
pause
exit /b
:fail
echo Setup failed. Check Python and internet connection.
pause
