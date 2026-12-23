@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\installed.ok" goto run

echo First-time setup. This needs internet and takes several minutes.
py -3.11 -m venv .venv
if errorlevel 1 goto nopython
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo ok> ".venv\installed.ok"

:run
if not exist "models\teeth_detector.pt" echo WARNING: copy your .pt model files into the "models" folder.
rem Keep models loaded between runs. Change 0 to 1 if the laptop runs out of memory.
set MEDITRON_LOW_MEMORY=0
".venv\Scripts\python.exe" -m streamlit run app.py --server.address localhost --browser.gatherUsageStats false
pause
exit /b

:nopython
echo Python 3.11 was not found. Install it from python.org, then run this file again.
pause
exit /b 1

:failed
echo Setup failed. Take a screenshot of the error above.
pause
exit /b 1
