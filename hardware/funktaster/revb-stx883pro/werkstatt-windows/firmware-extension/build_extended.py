from pathlib import Path
import concurrent.futures,hashlib,subprocess,json,argparse,tempfile
def build(root,tc,first=10,last=255):
    src=root/'source'/'funktaster_v2_nine_slot.c'
    out=root/'generated';out.mkdir(exist_ok=False)
    tool=lambda name:str(tc/(name+'.exe' if (tc/(name+'.exe')).exists() else name))
    def one(i):
        base=out/f'ATtiny13A_V2_N9_ID{i}'
        elf=base.with_suffix('.elf');hx=base.with_suffix('.hex');bn=base.with_suffix('.bin')
        subprocess.run([tool('avr-gcc'),'-mmcu=attiny13a','-Os','-std=gnu99','-Wall','-Wextra','-Werror','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',f'-DBUTTON_ID={i}',str(src),'-o',str(elf)],check=True,stdout=subprocess.DEVNULL)
        subprocess.run([tool('avr-objcopy'),'-O','ihex','-R','.eeprom',str(elf),str(hx)],check=True)
        subprocess.run([tool('avr-objcopy'),'-O','binary','-R','.eeprom',str(elf),str(bn)],check=True)
        size=bn.stat().st_size
        assert 0<size<=1024,(i,size)
        return {'id':i,'file':hx.name,'size':size,'sha256':hashlib.sha256(hx.read_bytes()).hexdigest(),'slot':(i-1)%9+1}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        items=[]
        for r in pool.map(one,range(first,last+1)):
            items.append(r)
            if r['id']%25==0:print('compiled',r['id'],flush=True)
    (out/'manifest.json').write_text(json.dumps({'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'compiler':subprocess.check_output([tool('avr-gcc'),'--version'],text=True).splitlines()[0],'profile':'N9 extended ID, shared 9 slots','physical_validated':False,'images':items},indent=2),encoding='utf-8')
    print('COMPILED',len(items),'max bytes',max(r['size'] for r in items),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--toolchain',required=True,type=Path);p.add_argument('--root',type=Path,default=Path(__file__).parent);a=p.parse_args();build(a.root.resolve(),a.toolchain.resolve())

