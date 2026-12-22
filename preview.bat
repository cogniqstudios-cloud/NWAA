@echo off
setlocal
cd /d "%~dp0"
set "APP_ENV=development"
set "WEBSITE_URL=http://127.0.0.1:5000"
set "NWAA_INSTANCE=%CD%\instance\preview"
set "MAIL_ENABLED=false"
set "AI_KEY= "
set "AI_URL= "
set "FLASK_DEBUG=0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" py -3.12 -m venv .venv
if errorlevel 1 goto fail
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto fail
"%PY%" -m flask --app app init-db
if errorlevel 1 goto fail
if not exist "instance\preview\.demo" (
    "%PY%" -m flask --app app demo-course
    if errorlevel 1 goto fail
)
if not exist "instance\preview\.owner" (
    echo Create your local preview owner. Use a unique test password.
    "%PY%" -m flask --app app create-owner
    if errorlevel 1 goto fail
    echo ready> "instance\preview\.owner"
)
echo Visit http://127.0.0.1:5000
"%PY%" -m flask --app app run --host=127.0.0.1 --port=5000
if errorlevel 1 goto fail
exit /b 0
:fail
echo Setup stopped. Read the error above and see README.md.
pause
exit /b 1
