@echo off
cd /d "%~dp0"
py -3.12 -m venv venv
if errorlevel 1 goto failed
venv\Scripts\python.exe -m pip install pymcuprog==3.19.4.61
if errorlevel 1 goto failed
echo UPDI-Werkzeug eingerichtet. AVRDUDE und HackRF-Tools bei Bedarf im Programm auswaehlen.
pause
exit /b 0
:failed
echo Einrichtung fehlgeschlagen. Python 3.12 und Internetzugang pruefen.
pause
exit /b 1
