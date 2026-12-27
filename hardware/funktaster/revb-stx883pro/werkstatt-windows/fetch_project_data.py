import urllib.request,pathlib,hashlib,csv,json
root=pathlib.Path(__file__).parent
repo='https://raw.githubusercontent.com/C31N/trainingsanzeige-releases/2e141faf1c7f44b455502866f93da6e8580ee06b/hardware/funktaster/revb-stx883pro/'
sets={'B0.10':('dokumentation-b10-d2',['documents/Buzzer_RevB_B010_Anleitung_Programmierung.pdf','manufacturing/01_JLCPCB_REVB_B010_S2_30x70_2L.zip','manufacturing/02_JLCPCB_BOM_35_SMD.csv','manufacturing/03_JLCPCB_REVB_B010_FINAL.csv','source/Buzzer_RevB_STX883PRO_Entwurf_B0.10_S2.zip']),
      'B0.11':('B0.11',['Bestueckung.pdf','Schaltplan.pdf','Programmierung-und-Musterpruefung.pdf','fertigung/Bestueckungspositionen.csv','fertigung/Stueckliste.csv','fertigung/Gerber-Bohrdaten-B0.11.zip'])}
def read(url):
 req=urllib.request.Request(url,headers={'User-Agent':'Buzzer-Werkstatt-documents'})
 with urllib.request.urlopen(req,timeout=20) as r:
  data=r.read(20*1024*1024+1)
 assert len(data)<=20*1024*1024
 return data
results={}
for version,(folder,files) in sets.items():
 manifest=read(repo+folder+'/SHA256SUMS.txt').decode('utf-8-sig')
 expected={line.split(maxsplit=1)[1].strip().lstrip('*').replace('\\','/').removeprefix('./'):line.split(maxsplit=1)[0].lower() for line in manifest.splitlines() if len(line.split())>=2}
 if version=='B0.11':files=files+[k for k in expected if k.startswith('kicad/')]
 out=root/'project-data'/version;out.mkdir(parents=True,exist_ok=True)
 results[version]=[]
 for rel in files:
  data=read(repo+folder+'/'+rel); sha=hashlib.sha256(data).hexdigest()
  assert sha==expected[rel],(rel,sha,expected.get(rel))
  target=out/rel if rel.startswith('kicad/') else out/pathlib.Path(rel).name
  target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
  results[version].append({'name':target.relative_to(out).as_posix(),'sha256':sha,'bytes':len(data)})
  print(version,rel,sha,flush=True)
guide=read('https://raw.githubusercontent.com/C31N/trainingsanzeige-releases/3fda8b00443e3415272b70b4738a895560ccb980/hardware/funktaster/revb-stx883pro/PROGRAMMIERUNG_B010_PRAXIS.md')
assert hashlib.sha1(b'blob '+str(len(guide)).encode()+b'\0'+guide).hexdigest()=='2576c158920873dff79220cf1dbb520e403acbea'
(root/'project-data'/'PRAKTISCHE_ANLEITUNG.md').write_bytes(guide)
(root/'project-data'/'manifest.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
bom=root/'project-data'/'B0.10'/'02_JLCPCB_BOM_35_SMD.csv'
with bom.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
assert len(rows)==19 and sum(len(r['Designator'].split(',')) for r in rows)==35
with (root/'parts.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['reference','part','value','lcsc'])
 for r in rows:w.writerow([r['Designator'],r['Footprint'],r['Comment'],r['LCSC Part #']])
print('35 references / 19 rows')
