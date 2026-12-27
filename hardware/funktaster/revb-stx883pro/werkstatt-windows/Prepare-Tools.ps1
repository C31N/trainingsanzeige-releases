param(
 [Parameter(Mandatory=$true)][string]$HackRfDir,
 [Parameter(Mandatory=$true)][string]$AvrdudeDir,
 [string]$Python = (Join-Path $PSScriptRoot 'venv\Scripts\python.exe')
)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$Python=(Resolve-Path -LiteralPath $Python).Path
$HackRfDir=(Resolve-Path -LiteralPath $HackRfDir).Path
$AvrdudeDir=(Resolve-Path -LiteralPath $AvrdudeDir).Path
$tools=Join-Path $PSScriptRoot 'tools'
if(Test-Path -LiteralPath $tools){throw 'tools existiert; nicht überschreiben. Neue Quellkopie verwenden.'}
foreach($name in 'HackRF','AVRDUDE\bin','AVRDUDE\etc'){New-Item -ItemType Directory -Force -Path (Join-Path $tools $name) | Out-Null}
foreach($f in 'hackrf_transfer.exe','fftw3f.dll','hackrf.dll','libusb-1.0.dll','pthreadVC3.dll'){Copy-Item -LiteralPath (Join-Path $HackRfDir $f) -Destination (Join-Path $tools 'HackRF')}
foreach($f in 'avrdude.exe','libusb0.dll'){Copy-Item -LiteralPath (Join-Path $AvrdudeDir "bin\$f") -Destination (Join-Path $tools 'AVRDUDE\bin')}
Copy-Item -LiteralPath (Join-Path $AvrdudeDir 'etc\avrdude.conf') -Destination (Join-Path $tools 'AVRDUDE\etc')
& $Python -c "import importlib.metadata as m; assert m.version('pymcuprog')=='3.19.4.61'; assert m.version('pyedbglib')=='2.24.2.18'"
if($LASTEXITCODE -ne 0){throw 'Erforderliche UPDI-Versionen nicht verfügbar.'}
& $Python -m PyInstaller --noconfirm --clean --console --name pymcuprog --distpath tools --workpath build-tools --collect-all pymcuprog --collect-all pyedbglib --copy-metadata pymcuprog --copy-metadata pyedbglib pymcuprog_entry.py
if($LASTEXITCODE -ne 0){throw 'Standalone-UPDI-Build fehlgeschlagen.'}
& $Python verify_tools.py --create
if($LASTEXITCODE -ne 0){throw 'Werkzeugmanifest fehlgeschlagen.'}

