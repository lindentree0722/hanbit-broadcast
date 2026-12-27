@echo off
setlocal
pushd "%~dp0" || exit /b 1
py -c "import mss; from PIL import Image; import websockets; from windows_capture import WindowsCapture" >nul 2>&1
if errorlevel 1 (
    echo Installing missing Hanbit dependencies...
    py -m pip install -r requirements-vision.txt
    if errorlevel 1 goto failed
    py -c "import mss; from PIL import Image; import websockets; from windows_capture import WindowsCapture"
    if errorlevel 1 goto failed
)
py desktop_vision.py
if errorlevel 1 goto failed
popd
exit /b 0
:failed
echo Hanbit startup failed. Check the error above.
pause
popd
exit /b 1
