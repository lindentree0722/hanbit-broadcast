@echo off
setlocal
pushd "%~dp0" || exit /b 1
py -3 replay_audit.py
if errorlevel 1 echo Check Python 3.10 or newer is installed.
pause
popd
