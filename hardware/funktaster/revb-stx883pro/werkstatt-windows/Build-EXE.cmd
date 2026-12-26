@echo off
cd /d "%~dp0"
if not exist "venv\Scripts\python.exe" (
  echo Bitte zuerst Setup-Werkstatt.cmd ausfuehren.
  exit /b 1
)
venv\Scripts\python.exe -m pip install pyinstaller
if errorlevel 1 exit /b 1
venv\Scripts\python.exe -m PyInstaller --noconfirm --windowed --name Buzzer-Werkstatt --distpath dist --workpath build --specpath . app.py
if errorlevel 1 exit /b 1
powershell -NoProfile -Command "Copy-Item -LiteralPath 'firmware','project-data','parts.csv','README.md' -Destination 'dist\Buzzer-Werkstatt' -Recurse -Force"
if errorlevel 1 exit /b 1
echo Fertig: dist\Buzzer-Werkstatt\Buzzer-Werkstatt.exe
