from pathlib import Path
import hashlib,json,zipfile,tempfile,shutil
import programmer
root=Path(__file__).resolve().parent
destination=root/'firmware'/'extended'
archive=root/'firmware'/'extended-firmware.zip'
if destination.exists():
    for i in range(10,256):programmer.firmware(i,'U4',root)
    print('Extended firmware verified');raise SystemExit(0)
with zipfile.ZipFile(archive) as z:
    raw=z.read('manifest.json')
    if hashlib.sha256(raw).hexdigest()!=programmer.EXTENDED_MANIFEST_SHA:raise SystemExit('Manifest mismatch')
    m=json.loads(raw);images=m['images'];expected={'manifest.json','instruction-model-verification.json'}|{x['file'] for x in images}
    if set(z.namelist())!=expected or len(z.namelist())!=len(expected):raise SystemExit('Unexpected or duplicate archive entries')
    for e in images:
        b=z.read(e['file'])
        if hashlib.sha256(b).hexdigest()!=e['sha256']:raise SystemExit('Firmware mismatch '+e['file'])
    proof=z.read('instruction-model-verification.json')
    if hashlib.sha256(proof).hexdigest()!=m['model_proof_sha256']:raise SystemExit('Model evidence mismatch')
    with tempfile.TemporaryDirectory(dir=root/'firmware') as tmp:
        staging=Path(tmp)/'extended';staging.mkdir()
        for name in sorted(expected):(staging/name).write_bytes(z.read(name))
        staging.rename(destination)
for i in range(10,256):programmer.firmware(i,'U4',root)
print('246 extended firmware images verified')

