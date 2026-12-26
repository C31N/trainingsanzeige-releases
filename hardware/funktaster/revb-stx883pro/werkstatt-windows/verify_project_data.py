import hashlib,pathlib,json
root=pathlib.Path(__file__).parent
manifest=json.loads((root/'project-data'/'manifest.json').read_text())
for v,items in manifest.items():
 for i in items:
  p=root/'project-data'/v/i['name']
  assert hashlib.sha256(p.read_bytes()).hexdigest()==i['sha256']
print('ORIGINAL_PROJECT_FILES',sum(map(len,manifest.values())))
