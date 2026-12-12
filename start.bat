@echo off
setlocal
cd /d "%~dp0" || exit /b 1
chcp 65001 >nul
set "APP_PY=.venv\Scripts\python.exe"

if not exist "%APP_PY%" (
    where python >nul 2>nul
    if errorlevel 1 goto missing_python
    python -m venv .venv || goto failed
)

fc /b "requirements.txt" ".venv\requirements.installed.txt" >nul 2>nul
if errorlevel 1 (
    "%APP_PY%" -m pip install --disable-pip-version-check -r requirements.txt || goto failed
    copy /y "requirements.txt" ".venv\requirements.installed.txt" >nul || goto failed
)

"%APP_PY%" -m app.launch
if errorlevel 1 goto failed
exit /b 0

:missing_python
echo Python was not found on PATH.
:failed
echo Startup failed. See the message above.
pause
exit /b 1
