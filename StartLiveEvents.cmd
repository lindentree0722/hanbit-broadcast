@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "HANBIT_LIVE_EVENTS=1"
echo Hanbit LiveEvents experiment - observer PC only.
echo No game configuration will be modified.
if /i "%~1"=="vision" (
    call StartVision.cmd
) else (
    echo OCR disabled for this test.
    py desktop.py
    if errorlevel 1 pause
)
popd
