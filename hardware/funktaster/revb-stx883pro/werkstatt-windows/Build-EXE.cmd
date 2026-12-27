@echo off
cd /d "%~dp0"
if not exist "venv\Scripts\python.exe" (
  echo Bitte zuerst Setup-Werkstatt.cmd ausfuehren.
  exit /b 1
)
venv\Scripts\python.exe -B verify_tools.py
if errorlevel 1 (
  echo Bitte zuerst Prepare-Tools.ps1 ausfuehren.
  exit /b 1
)
venv\Scripts\python.exe -m pip install pyinstaller
if errorlevel 1 exit /b 1
venv\Scripts\python.exe -m PyInstaller --noconfirm --windowed --name Buzzer-Werkstatt --icon Buzzer-Werkstatt.ico --distpath dist --workpath build --specpath . app.py
if errorlevel 1 exit /b 1
powershell -NoProfile -Command "Copy-Item -LiteralPath 'firmware','project-data','parts.csv','README.md','Buzzer-Werkstatt.ico','Buzzer-Logo.png','Setup-Programmierwerkzeuge.cmd','SETUP-VORLAGE.json','README-Vergussvergleich.md','tools' -Destination 'dist\Buzzer-Werkstatt' -Recurse -Force"
if errorlevel 1 exit /b 1
echo Fertig: dist\Buzzer-Werkstatt\Buzzer-Werkstatt.exe
