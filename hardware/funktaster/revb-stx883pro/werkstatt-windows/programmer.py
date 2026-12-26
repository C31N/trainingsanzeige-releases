"""Guarded programmer for the pool buzzer hardware, no automatic USB writes."""
import hashlib, json, os, re, subprocess, datetime, shutil, sys
from pathlib import Path
from intelhex import IntelHex
ROOT=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
HOLD='63e557235adffdc2c65c94177741f8966084850d9d334701b7bd607a773e47a8'
N9=['fca18d7b82fba64538d2c55470194ce92cc28b87b5c2ae96d98de0dfa978dceb','b1e852253fc836a1893959737462a8f66b346ad04375d49095fb977d9fcd74bc','b5e1c77f5eebedfa412f03b79ede44cf3df340f4a2bf29af53c101b0ff53eb97','190e09385a2b4641c1dcfd64adb6eb8bc7dd292d084849fa5fa31bf192b00f41','900eafb6e61d337d762635e4cdc7031dfb30e0e11a27639f69a1d34ef08bfe93','a93b2b6b620a0134238ea0c42bcbe69bfe0bac13b4742b0b22b35a33a9293c2e','18a0c1a1357ef63f703ea50e645b040ea201bfcb1b3af64405a2d66056405bb8','f5d00d70876a376804e1e0936593f3906d021aa2c0f55511fc13e5f1a0543f11','5e4a0a47407deea267924d395a50c56ac6fcdf27dbf132d82339479e07e17827']
class Stop(Exception):pass
def hashfile(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def firmware(i,chip,root=ROOT):
    if i not in range(1,10) or chip not in ('U1','U4'):raise Stop('Ungültige Geräteauswahl.')
    name='ATtiny402_HOLD_RevA.hex' if chip=='U1' else f'ATtiny13A_V2_N9_ID{i}.hex'
    p=root/'firmware'/name
    if not p.is_file():raise Stop('Geprüfte Firmware fehlt.')
    if hashfile(p)!=(HOLD if chip=='U1' else N9[i-1]):raise Stop('Firmware-Prüfsumme falsch.')
    return p
def logical(p,size):
    h=IntelHex(str(p))
    if any(not 0<=i<size for i in h.addresses()):raise Stop('HEX-Adressen außerhalb des Flashspeichers.')
    return bytes(h[i] for i in range(size))
def port_ok(port,chip):
    from serial.tools import list_ports
    ids=(0x1a86,0x7523) if chip=='U1' else (0x16c0,0x2a9b)
    return sum(x.device.upper()==port.upper() and (x.vid,x.pid)==ids for x in list_ports.comports())==1
def u1_fuses(output):
    m=re.search(r'0x001280:\s*((?:[0-9A-Fa-f]{2}\s+){8}[0-9A-Fa-f]{2})',output)
    if not m:raise Stop('Fuse-Rücklesung nicht interpretierbar.')
    return tuple(int(x,16) for x in m.group(1).split())
def validate_u1(f):
    if len(f)!=9 or f[0]!=0 or f[1] not in (0x00,0x56) or (f[2]&0x83)!=0x02 or f[5]!=0xf6 or (f[6]&7)!=7 or f[7:]!=(0,0):
        raise Stop('Unerwartete U1-Fuses; kein automatisches Schreiben.')
def detect_tools():
    home=Path.home()
    hack=shutil.which('hackrf_transfer') or str(home/'Documents/HackRF-Empfang/tools/hackrf_transfer.exe')
    pym=(ROOT/'venv'/'Scripts'/'pymcuprog.exe') if getattr(sys,'frozen',False) else Path(sys.executable).with_name('pymcuprog.exe')
    if not pym.exists():
        p=home/'Documents/Buzzer-2-Programmierung-20261226/venv/Scripts/pymcuprog.exe'
        if p.exists():pym=p
    base=Path(os.environ.get('LOCALAPPDATA',''))/'Arduino15/packages/arduino/tools/avrdude/6.3.0-arduino17'
    avr=base/'bin/avrdude.exe';conf=base/'etc/avrdude.conf'
    return {'hackrf':hack,'pymcuprog':str(pym),'avrdude':str(avr),'avrdude_conf':str(conf)}
def _run(args,folder,log,emit):
    emit('> '+' '.join(str(x) for x in args))
    q=subprocess.run([str(x) for x in args],cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',timeout=75,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    (folder/log).write_text(q.stdout,encoding='utf-8')
    emit(q.stdout)
    if q.returncode:raise Stop(f'Programmiertool meldet Fehler ({q.returncode}). Kein erneutes Löschen. Anschluss prüfen; erneut erst nach Geräteerkennung.')
    return q.stdout
def operate(i,chip,port,tools,mode='verify',allow_overwrite=False,emit=print,root=ROOT,runner=_run,check_port=port_ok,revision='B0.10'):
    if mode not in ('verify','program'):raise Stop('Ungültiger Modus.')
    if revision not in ('B0.10','B0.11'):raise Stop('Ungültige Platinenrevision.')
    if not re.fullmatch(r'COM[1-9][0-9]*',port,re.I):raise Stop('Ungültiger COM-Port.')
    if not check_port(port,chip):raise Stop('USB-Programmer stimmt nicht mit Auswahl überein.')
    fw=firmware(i,chip,root)
    folder=root/'protokolle'/f'Buzzer-{i:02d}-{chip}-{datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")}'
    folder.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(fw,folder/fw.name)
    if hashfile(folder/fw.name)!=hashfile(fw):raise Stop('Firmwarekopie fehlerhaft.')
    def run(args,name):return runner(args,folder,name,emit)
    size=4096 if chip=='U1' else 1024
    expected=logical(fw,size)
    # Backups and device identification first, even if an earlier run was incomplete.
    if chip=='U1':
        exe=Path(tools['pymcuprog'])
        if not exe.is_file():raise Stop('pymcuprog fehlt.')
        common=['-t','uart','-u',port,'-d','attiny402']
        def up(op,*args,name):return run([exe,op,*common,*args],name)
        if '1E9227' not in up('ping',name='ping.log').upper():raise Stop('ATtiny402-Signatur fehlt.')
        f=u1_fuses(up('read','-m','fuses',name='fuses-before.log'));validate_u1(f)
        up('read','-m','flash','-f','flash-before.hex',name='flash-before.log')
        up('read','-m','eeprom','-f','eeprom-before.hex',name='eeprom-before.log')
        current=logical(folder/'flash-before.hex',size)
        if mode=='program':
            if current!=expected:
                if current!=b'\xff'*size and not allow_overwrite:raise Stop('U1 enthält andere Firmware: Sicherung vorhanden, Überschreiben nicht freigegeben.')
                up('write','-f',str(fw),'--erase','--verify',name='flash-write.log')
            if f[1]!=0x56:up('write','-m','fuses','-o','1','-l','0x56','--verify',name='fuse-write.log')
        after=u1_fuses(up('read','-m','fuses',name='fuses-after.log'));validate_u1(after)
        up('read','-m','flash','-f','flash-after.hex',name='flash-after.log')
        complete=logical(folder/'flash-after.hex',size)==expected and after[1]==0x56 and after[:1]+after[2:]==f[:1]+f[2:]
    else:
        exe=Path(tools['avrdude']);conf=Path(tools['avrdude_conf'])
        if not exe.is_file() or not conf.is_file():raise Stop('AVRDUDE oder Konfiguration fehlt.')
        args=[exe,'-C',conf,'-p','t13','-c','stk500v2','-P',port,'-B','50']
        def avr(*cmd,name):return run([*args,*cmd],name)
        def read(stage,eeprom=False):
            u=['-n','-U',f'flash:r:flash-{stage}.hex:i','-U',f'lfuse:r:lfuse-{stage}.txt:h','-U',f'hfuse:r:hfuse-{stage}.txt:h','-U',f'lock:r:lock-{stage}.txt:h']
            if eeprom:u+=['-U',f'eeprom:r:eeprom-{stage}.hex:i']
            if '0x1e9007' not in avr(*u,name=f'read-{stage}.log').lower():raise Stop('ATtiny13A-Signatur fehlt.')
            return tuple(int((folder/f'{x}-{stage}.txt').read_text().strip(),16) for x in ('lfuse','hfuse','lock'))
        f=read('before',True)
        if f[0] not in (0x6a,0x76) or f[1] not in (0xff,0xfb) or f[2]!=0x3f:raise Stop('Unerwartete U4-Fuses oder Lockbits.')
        current=logical(folder/'flash-before.hex',size)
        if mode=='program':
            if current!=expected:
                if current!=b'\xff'*size and not allow_overwrite:raise Stop('Andere Sender-ID oder Firmware erkannt; Sicherung vorhanden, kein Überschreiben.')
                avr('-U',f'flash:w:{fw.name}:i',name='flash-write.log')
            if f[:2]!=(0x76,0xfb):avr('-U','lfuse:w:0x76:m','-U','hfuse:w:0xFB:m',name='fuse-write.log')
        after=read('after')
        complete=logical(folder/'flash-after.hex',size)==expected and after==(0x76,0xfb,0x3f)
    result={'buzzer':i,'revision':revision,'chip':chip,'mode':mode,'firmware':fw.name,'firmware_sha256':hashfile(fw),
        'full_flash_size':size,'fuses_before':[f'{x:02X}' for x in f],'fuses_after':[f'{x:02X}' for x in after],
        'verified':complete,'folder':str(folder)}
    (folder/'result.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    emit('VOLLSTÄNDIG VERIFIZIERT' if complete else 'NICHT VERIFIZIERT: Flash oder Fuses weichen ab')
    return result
