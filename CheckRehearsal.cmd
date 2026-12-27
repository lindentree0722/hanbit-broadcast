@echo off
setlocal
pushd "%~dp0" || exit /b 1
py rehearsal_check.py
pause
popd
