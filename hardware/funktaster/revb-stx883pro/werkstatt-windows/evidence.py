from pathlib import Path
import json
import programmer
def _unique_report_members(pairs):
    """Reject ambiguous saved proof instead of silently choosing a duplicate value."""
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('Mehrdeutiges Rueckleseprotokoll: doppeltes JSON-Feld')
        result[key]=value
    return result
def readback_evidence(root,ident,revision,chip):
    results=Path(root)/'protokolle'
    if type(ident) is not int or not 1<=ident<=255 or chip not in ('U1','U4') or revision not in ('B0.10','B0.11'):
        return {'status':'OFFEN','detail':'Ungueltige Auswahl fuer den Ruecklesenachweis'}
    # Scope the directory search to the selected physical label and chip. A
    # corrupt or unfinished report for another ID cannot influence this one.
    dirs=sorted((p for p in results.glob(f'Buzzer-{ident:02d}-{chip}-*') if p.is_dir()),key=lambda p:p.name.split('-',3)[-1],reverse=True)
    for folder in dirs:
        result=folder/'result.json'
        if not result.is_file():
            return {'status':'OFFEN','detail':'Letzter Programmierversuch ohne vollständigen Rücklesenachweis','folder':folder.name}
        try:
            r=json.loads(result.read_text(encoding='utf-8'),object_pairs_hook=_unique_report_members)
            if not isinstance(r,dict) or type(r.get('buzzer')) is not int or (r.get('buzzer'),r.get('chip'))!=(ident,chip):
                raise ValueError('Ordner und Ruecklese-ID/Chip stimmen nicht ueberein')
            if r.get('revision') not in ('B0.10','B0.11'):
                raise ValueError('Rueckleseprotokoll ohne gueltige Revision')
            # A positively identified report for the other known revision
            # does not invalidate this revision. Unknown/corrupt reports do.
            if r['revision']!=revision:continue
            firmware=programmer.firmware(ident,chip,Path(root));size=4096 if chip=='U1' else 1024
            if r.get('verified') is not True or r.get('full_flash_size')!=size or r.get('firmware_sha256')!=programmer.hashfile(firmware):raise ValueError('Firmware-/Rücklesenachweis stimmt nicht')
            if programmer.logical(folder/'flash-after.hex',size)!=programmer.logical(firmware,size):raise ValueError('Flash-Rücklesen weicht ab')
            f=tuple(int(x,16) for x in r['fuses_after'])
            if chip=='U1':
                programmer.validate_u1(f)
                if f[1]!=0x56:raise ValueError('U1 BOD-Fuse nicht bestätigt')
            elif f!=(0x76,0xfb,0x3f):raise ValueError('U4 Fuses/Lockbits nicht bestätigt')
            return {'status':'BELEGT','detail':f'{size} Flashbytes rückgelesen; Fuses bestätigt','folder':folder.name,'firmware_sha256':r['firmware_sha256']}
        except Exception as e:return {'status':'OFFEN','detail':str(e),'folder':folder.name}
    return {'status':'OFFEN','detail':'Kein passendes vollständiges Rückleseprotokoll gespeichert'}
def slot_plan(ids):
    """N9 scheduling is an ID mapping, never a measured collision or simultaneity result."""
    selected=sorted({i for i in ids if type(i) is int and 1<=i<=255})
    slots={}
    for i in selected:slots.setdefault((i-1)%9+1,[]).append(i)
    shared={str(k):v for k,v in sorted(slots.items()) if len(v)>1}
    return {'ids':selected,'unique_slots':len(slots),'slots':{str(k):v for k,v in sorted(slots.items())},
            'shared_slots':shared,'simultaneous_qualified':False}

def slot_summary(plan):
    s=slot_plan(plan)
    if not s['ids']:return 'Kein Prüfplan; gleichzeitige Kontaktzeiten nicht nachgewiesen.'
    base=f"{len(s['ids'])} IDs / {s['unique_slots']}/9 N9-Funkslots. "
    if s['shared_slots']:
        return base+f"{len(s['shared_slots'])} mehrfach belegte Slots: Kollisionen möglich; einzeln prüfen. Gleichzeitige Kontaktzeiten nicht nachgewiesen."
    return base+'Slots unterschiedlich; keine Zusicherung gleichzeitiger Funk- oder Kontaktprüfung.'

def capture_qualifies(capture):
    """Normal live stop ends acquisition; a stopped file is only a prefix."""
    if not isinstance(capture,dict):return False
    return capture.get('state')=='complete' or (capture.get('state')=='stopped' and capture.get('mode')=='live')

def evidence(root,ident,revision,capture,plan,counter):
    u1=readback_evidence(root,ident,revision,'U1');u4=readback_evidence(root,ident,revision,'U4')
    n,f,c=counter.row(ident);expected=plan.get(ident)
    if not capture_qualifies(capture):
        radio='OFFEN'
        detail=('Dateiauswertung abgebrochen; vollständige Datei nicht ausgewertet'
                if capture and capture.get('mode')=='replay' and capture.get('state')=='stopped'
                else 'Keine abgeschlossene auswertbare Funkaufnahme für diese Sitzung')
    elif expected is None:
        radio='BEOBACHTET' if n else 'OFFEN';detail=f'{n} empfangene Druckereignisse; keine Sollzahl'
    elif n==expected and c==n and f==4*n:
        radio='BELEGT';detail=f'{n}/{expected} erwartete Drücke erkannt; {f}/{4*n} CRC-Telegramme; {c}/{n} vollständige Wiederholungsgruppen'
    elif n==expected:
        radio='ABWEICHUNG';detail=f'{n}/{expected} Drücke erkannt, Wiederholungen unvollständig; {f}/{4*n} CRC-Telegramme; {c}/{n} vollständige Gruppen'
    else:
        radio='ABWEICHUNG';detail=f'{n}/{expected} erwartete Drücke erkannt; {f}/{4*n} CRC-Telegramme; {c}/{n} vollständige Gruppen'
    return {'U1':u1,'U4':u4,'RF':{'status':radio,'detail':detail,'events':n,'frames':f,'complete_events':c,'expected':expected},'hardware_release':False,'slot_plan':slot_plan(plan)}



def selftest_isolation(resource_root):
    """Explicit packaged self-test; synthetic proof folders only, never hardware."""
    import tempfile,shutil
    with tempfile.TemporaryDirectory(prefix='buzzer-evidence-selftest-') as tmp:
        root=Path(tmp);(root/'firmware').mkdir();(root/'protokolle').mkdir()
        original=programmer.firmware(2,'U4',Path(resource_root));fw=root/'firmware'/original.name;shutil.copyfile(original,fw)
        def make(folder,**overrides):
            record={'revision':'B0.10','buzzer':2,'chip':'U4','verified':True,'full_flash_size':1024,'firmware_sha256':programmer.hashfile(fw),'fuses_after':['76','fb','3f']}
            record.update(overrides);folder.mkdir();(folder/'result.json').write_text(json.dumps(record),encoding='utf8');shutil.copyfile(fw,folder/'flash-after.hex')
        def read():return readback_evidence(root,2,'B0.10','U4')
        make(root/'protokolle'/'Buzzer-02-U4-20260101-000001')
        other=root/'protokolle'/'Buzzer-10-U4-20260101-000002';other.mkdir();(other/'result.json').write_text('{BROKEN',encoding='utf8')
        assert read()['status']=='BELEGT'
        latest=root/'protokolle'/'Buzzer-02-U4-20260101-000003';latest.mkdir();(latest/'result.json').write_text('{BROKEN',encoding='utf8')
        assert read()['status']=='OFFEN' and read()['folder']==latest.name
        latest=root/'protokolle'/'Buzzer-02-U4-20260101-000004';make(latest,verified='false')
        assert read()['status']=='OFFEN' and read()['folder']==latest.name
        latest=root/'protokolle'/'Buzzer-02-U4-20260101-000005';make(latest,buzzer=3)
        assert read()['status']=='OFFEN' and read()['folder']==latest.name
        return {'testonly':True,'synthetic_cases':4,'passed':True,'hardware_access':False,'production_evidence_written':False}
