from pathlib import Path,PurePosixPath
import argparse,base64,json,re,subprocess,tarfile,hashlib
HERE=Path(__file__).resolve().parent
sha=lambda x:hashlib.sha256(x).hexdigest()
def read_package(path):
 if path.suffix=='.gz':
  with tarfile.open(path) as t:
   m=t.getmembers(); assert all(x.isfile() and not PurePosixPath(x.name).is_absolute() and '..' not in PurePosixPath(x.name).parts for x in m)
   assert len(set(x.name for x in m))==len(m)
   data={x.name:t.extractfile(x).read() for x in m if x.name.startswith('frontend/dist/') or x.name=='app/main.py'}
  return {k.removeprefix('frontend/dist/'):v for k,v in data.items() if k.startswith('frontend/dist/')},data['app/main.py']
 j=json.loads(path.read_text(encoding='utf-8'));return {k:base64.b64decode(v,validate=True) for k,v in j['files'].items()},None

def suite(path):
 assets,csp=read_package(path);results={}
 def check(name,flag):results[name]=bool(flag)
 def one(pattern):
  keys=[k for k in assets if re.fullmatch(pattern,k)];assert len(keys)==1,(pattern,keys);return keys[0],assets[keys[0]].decode('utf-8')
 entry,ej=one(r'assets/display-[^/]+\.js'); clock,cj=one(r'assets/clock-appearance-[^/]+\.js'); css,cd=one(r'assets/display-[^/]+\.css'); index,ij=one(r'assets/index-[^/]+\.js'); global_css,gcd=one(r'assets/index-[^/]+\.css'); html=assets['index.html'].decode('utf-8') if 'index.html' in assets else ''
 check('vite_actual_entry_dependency_closure',all(k in ij for k in [entry,clock,css]) and PurePosixPath(clock).name in ej)
 check('global_fixed_virtual_canvas',bool(re.search(r'\.display-shell\{[^}]*width:3840px;height:2160px;transform:translate\(-50%,-50%\) scale\(var\(--display-scale, 1\)\)',gcd)))
 check('entry_transform_kept',bool(re.search(r'Math\.min\(window\.innerWidth/\w+,window\.innerHeight/\w+\);document\.documentElement\.style\.setProperty\("--display-scale",String\(',ej)))
 widthrule=re.search(r'\.display-shell\.button-test-screen\.rf-test-screen\s*\{([^}]+)\}',cd)
 check('no_viewport_width_override_on_scaled_shell', bool(widthrule and not re.search(r'(?:^|;)\s*width\s*:',widthrule.group(1))))
 refs=set(re.findall(r'(?:assets/|\./)([\w-]+\.(?:css|js))',ij+'\n'+ej+'\n'+cj+'\n'+html)); check('all_local_asset_refs_present',all('assets/'+k in assets for k in refs))
 sw=assets['sw.js'].decode(); m=re.search(r'const CORE_ASSETS = (\[.*?\]);',sw); assert m; items=json.loads(m.group(1)); check('service_worker_all_core_hashes_and_sizes',len(items)>0 and all((p:=x['path'].lstrip('/')) in assets and sha(assets[p])==x['sha256'] and len(assets[p])==x['bytes'] for x in items))
 if csp:
  check('pi_strict_style_src_no_inline_or_eval_weakening',b"style-src 'self' {shell_hashes['style']}" in csp and b"script-src 'self' {shell_hashes['script']}" in csp and not re.search(rb"style-src[^;\n]*unsafe-inline",csp))
 # Web CSP can be set outside package; do not claim a header check when source absent.
 start=cj.index('function Ut('); end=cj.index('\n}',start)+2; renderer=cj[start:end]; m=re.search(r'\(\(\)=>\{const rf=f\.firstElementChild,.*?\}\)\(\)(?=,f\.firstElementChild\.style\.setProperty)',ej)
 bridge=m.group(0) if m else None
 check('entry_bridge_exact_rf_insert_path',bool(bridge and re.search(r'f\.innerHTML=\w+\(e\.button_test,\w+,\w+,.*?'+re.escape(bridge),ej)))
 proc=subprocess.run(['node',str(HERE/'probe.cjs')],input=json.dumps({'renderer':renderer,'bridge':bridge}),encoding='utf-8',capture_output=True,check=True,timeout=10)
 results.update(json.loads(proc.stdout));return {'package_sha256':sha(path.read_bytes()),'assets':{'entry':entry,'clock':clock,'display_css':css,'index':index,'global_css':global_css},'tests':results,'passed':sum(v is True for v in results.values()),'total':len(results)}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('package',type=Path);args=p.parse_args();out=suite(args.package);print(json.dumps(out,indent=2));raise SystemExit(0 if out['passed']==out['total'] else 1)
