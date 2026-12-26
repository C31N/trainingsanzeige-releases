from pathlib import Path
import json
import programmer
def readback_evidence(root,ident,revision,chip):
    results=Path(root)/'protokolle'
    dirs=sorted((p for p in results.glob(f'Buzzer-*-{chip}-*') if p.is_dir()),key=lambda p:p.name.split('-',3)[-1],reverse=True)
    for folder in dirs:
        result=folder/'result.json'
        if not result.is_file():
            if folder.name.startswith(f'Buzzer-{ident:02d}-{chip}-'):return {'status':'OFFEN','detail':'Letzter Programmierversuch ohne vollständigen Rücklesenachweis','folder':folder.name}
            continue
        try:
            r=json.loads(result.read_text(encoding='utf-8'))
            if r.get('revision')!=revision:continue
            if (r.get('buzzer'),r.get('chip'))!=(ident,chip):continue
            firmware=programmer.firmware(ident,chip,Path(root));size=4096 if chip=='U1' else 1024
            if not r.get('verified') or r.get('full_flash_size')!=size or r.get('firmware_sha256')!=programmer.hashfile(firmware):raise ValueError('Firmware-/Rücklesenachweis stimmt nicht')
            if programmer.logical(folder/'flash-after.hex',size)!=programmer.logical(firmware,size):raise ValueError('Flash-Rücklesen weicht ab')
            f=tuple(int(x,16) for x in r['fuses_after'])
            if chip=='U1':
                programmer.validate_u1(f)
                if f[1]!=0x56:raise ValueError('U1 BOD-Fuse nicht bestätigt')
            elif f!=(0x76,0xfb,0x3f):raise ValueError('U4 Fuses/Lockbits nicht bestätigt')
            return {'status':'BELEGT','detail':f'{size} Flashbytes rückgelesen; Fuses bestätigt','folder':folder.name,'firmware_sha256':r['firmware_sha256']}
        except Exception as e:return {'status':'OFFEN','detail':str(e),'folder':folder.name}
    return {'status':'OFFEN','detail':'Kein passendes vollständiges Rückleseprotokoll gespeichert'}
def evidence(root,ident,revision,capture,plan,counter):
    u1=readback_evidence(root,ident,revision,'U1');u4=readback_evidence(root,ident,revision,'U4')
    n,f,c=counter.row(ident);expected=plan.get(ident)
    if not capture or capture.get('state') not in ('complete','stopped'):
        radio='OFFEN';detail='Keine abgeschlossene auswertbare Funkaufnahme für diese Sitzung'
    elif expected is None:
        radio='BEOBACHTET' if n else 'OFFEN';detail=f'{n} empfangene Druckereignisse; keine Sollzahl'
    elif n==expected:
        radio='BELEGT';detail=f'{n}/{expected} erwartete Drücke erkannt; {f}/{4*n} CRC-Telegramme'
    else:
        radio='ABWEICHUNG';detail=f'{n}/{expected} erwartete Drücke erkannt; {f}/{4*n} CRC-Telegramme'
    return {'U1':u1,'U4':u4,'RF':{'status':radio,'detail':detail,'events':n,'frames':f,'complete_events':c,'expected':expected},'hardware_release':False}

