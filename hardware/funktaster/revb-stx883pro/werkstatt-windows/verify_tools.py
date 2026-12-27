from pathlib import Path
import argparse,hashlib,json
REQUIRED=('HackRF/hackrf_transfer.exe','HackRF/hackrf.dll','HackRF/libusb-1.0.dll','HackRF/fftw3f.dll','HackRF/pthreadVC3.dll','AVRDUDE/bin/avrdude.exe','AVRDUDE/bin/libusb0.dll','AVRDUDE/etc/avrdude.conf','pymcuprog/pymcuprog.exe')
def inventory(base):
    for rel in REQUIRED:
        if not (base/rel).is_file():raise SystemExit('Werkzeug fehlt: '+rel)
    if not (base/'pymcuprog'/'_internal'/'python312.dll').is_file():raise SystemExit('Eigenständige UPDI-Laufzeit fehlt.')
    return {p.relative_to(base).as_posix():{'size':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(base.rglob('*')) if p.is_file() and p.name!='manifest.json'}
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parent/'tools')
    parser.add_argument('--create',action='store_true')
    a=parser.parse_args();base=a.root.resolve();manifest=base/'manifest.json'
    actual=inventory(base)
    if a.create:
        if manifest.exists():raise SystemExit('Manifest existiert bereits; neue explizite Werkzeugmappe verwenden.')
        manifest.write_text(json.dumps({'pymcuprog':'3.19.4.61','avrdude':'6.3.0-arduino17','files':actual},indent=2),encoding='utf-8')
    else:
        expected=json.loads(manifest.read_text(encoding='utf-8'))['files']
        if expected!=actual:raise SystemExit('Werkzeugmanifest stimmt nicht mit tatsächlichen Dateien überein.')
    print('PORTABLE_TOOL_FILES',len(actual),'BYTES',sum(x['size'] for x in actual.values()))
if __name__=='__main__':main()

