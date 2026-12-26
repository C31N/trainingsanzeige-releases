@echo off
cd /d "%~dp0"
echo Die Werkzeuge befinden sich im Unterordner tools.
echo USB-Treiber werden nicht automatisch installiert.
if not exist "tools\HackRF\hackrf_transfer.exe" goto fehlt
if not exist "tools\pymcuprog\pymcuprog.exe" goto fehlt
if not exist "tools\AVRDUDE\bin\avrdude.exe" goto fehlt
if not exist "tools\AVRDUDE\etc\avrdude.conf" goto fehlt
echo Alle vier Standardpfade vorhanden. Buzzer-Werkstatt.exe oeffnen.
pause
exit /b 0
:fehlt
echo Werkzeug fehlt. Vollstaendigen portablen Ordner erneut entpacken.
pause
exit /b 1
