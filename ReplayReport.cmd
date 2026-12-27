@echo off
setlocal
pushd "%~dp0" || exit /b 1
if "%~1"=="" (
    py -3 replay_report.py
) else (
    py -3 replay_report.py "%~f1"
)
pause
popd
