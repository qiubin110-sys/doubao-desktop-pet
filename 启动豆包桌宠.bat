@echo off
setlocal
cd /d "%~dp0"
set "LOG=%~dp0crash.log"
if exist "%LOG%" del "%LOG%"

rem 优先使用本机安装的 Python 3.12 / 3.11 / 3.10
set "PYW="
for %%P in ("%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" "%LOCALAPPDATA%\Programs\Python\Python311\pythonw.exe" "%LOCALAPPDATA%\Programs\Python\Python310\pythonw.exe") do (
    if not defined PYW if exist %%P set "PYW=%%~P"
)

rem 没找到就退回 PATH 里的 pythonw
if not defined PYW (
    for /f "delims=" %%i in ('where pythonw 2^>nul') do (
        if not defined PYW set "PYW=%%i"
    )
)
if not defined PYW goto nopython

"%PYW%" -c "import PyQt5.QtWidgets, PIL" 2>"%LOG%"
if errorlevel 1 goto nodeps

start "" "%PYW%" "doubao_pet.py"
exit /b

:nodeps
echo [x] Python missing PyQt5 / Pillow >> "%LOG%"
echo. >> "%LOG%"
echo Fix: open this folder in terminal and run >> "%LOG%"
echo     python -m pip install -r requirements.txt >> "%LOG%"
start "" notepad "%LOG%"
exit /b

:nopython
echo [x] pythonw.exe not found >> "%LOG%"
echo. >> "%LOG%"
echo Fix: install Python 3 from python.org and tick "Add python.exe to PATH" >> "%LOG%"
start "" notepad "%LOG%"
exit /b