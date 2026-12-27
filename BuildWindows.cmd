@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv || goto failed
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install -r requirements-vision.txt "pyinstaller>=6,<7" || goto failed
"%PY%" -m unittest discover || goto failed
if exist dist\HanbitBroadcast (
    echo Existing build found. Move it to a safe directory first.
    goto failed
)
"%PY%" -m PyInstaller --clean --onedir --name HanbitBroadcast --collect-all windows_capture --add-data "assets;assets" --add-data "broadcast.css;." --add-data "graphics.html;." --add-data "draft.html;." --add-data "draft_full.html;." --add-data "scoreboard.html;." desktop_vision.py || goto failed
echo Copy the entire dist\HanbitBroadcast folder to the broadcast PC.
popd
pause
exit /b 0
:failed
echo Build stopped. Check the message above.
popd
pause
exit /b 1
