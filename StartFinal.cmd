@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "HANBIT_LIVE_EVENTS="
set "HANBIT_ESTIMATE_PATCH="
echo Hanbit 2026 - Tournament
echo Game   http://127.0.0.1:8765/
echo Draft  http://127.0.0.1:8765/draft-full
echo Result http://127.0.0.1:8765/graphics?screen=result
for %%F in (desktop_vision.py scoreboard.html draft_full.html requirements-vision.txt requirements-obs.txt assets\hanbit-2026.webp) do if not exist "%%F" goto missing
set "PYTHON_CMD=py"
py -c "import tkinter" >nul 2>&1
if not errorlevel 1 goto ready
set "PYTHON_CMD=python"
python -c "import tkinter" >nul 2>&1
if errorlevel 1 goto nopython
:ready
%PYTHON_CMD% -c "import mss, websockets; from PIL import Image; from windows_capture import WindowsCapture" >nul 2>&1
if not errorlevel 1 goto run
echo Installing missing dependencies...
%PYTHON_CMD% -m pip install -r "%CD%\requirements-vision.txt"
if errorlevel 1 goto failed
%PYTHON_CMD% -c "import mss, websockets; from PIL import Image; from windows_capture import WindowsCapture"
if errorlevel 1 goto failed
:run
%PYTHON_CMD% desktop_vision.py
if errorlevel 1 goto failed
popd
exit /b 0
:missing
echo Extract the entire ZIP to a new folder before running StartFinal.cmd.
goto failed
:nopython
echo Python 3 with Tkinter is required.
:failed
echo Startup failed. Keep your previous working folder as backup.
pause
popd
exit /b 1
