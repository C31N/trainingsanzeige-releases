@echo off
cd /d "%~dp0"
py -3.12 -m venv venv
if errorlevel 1 goto failed
venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failed
venv\Scripts\python.exe verify_project_data.py
if errorlevel 1 venv\Scripts\python.exe fetch_project_data.py
if errorlevel 1 goto failed
venv\Scripts\python.exe prepare_extended_firmware.py
if errorlevel 1 goto failed
echo Fertig. Start-Werkstatt.cmd oeffnen.
pause
exit /b 0
:failed
echo Einrichtung fehlgeschlagen. Python 3.12 und Internetzugang pruefen.
pause
exit /b 1
