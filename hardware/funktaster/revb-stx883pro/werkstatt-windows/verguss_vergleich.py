"""Receive-only paired comparison of raw IQ. No calibration to absolute dBm."""
import argparse,hashlib,json,math,statistics
from pathlib import Path
import numpy as np
from rf import RATE,CENTER,analyze_file
WINDOW_S=.010
CLIP_LIMIT=.001
MIN_PRESS=10
def sha_file(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def frame_measure(raw,t):
 lo=round((t-WINDOW_S)*RATE)*2;hi=round(t*RATE)*2
 if not (0<=lo<hi<=len(raw)): raise ValueError('frame window outside complete capture')
 samples=np.asarray(raw[lo:hi]);a=samples.reshape(-1,2).astype(np.float32)
 power=(a*a).sum(axis=1)
 clipped=float(np.mean((samples==127)|(samples==-128)))
 p90=float(np.percentile(power,90))
 return {'end_s':float(t),'clip_fraction':clipped,'power_p90_adc2':p90}
def summarize(frames,expected,noise):
 if not isinstance(expected,int) or expected<=0:raise ValueError('expected presses must be positive')
 if not math.isfinite(noise) or noise<=0:raise ValueError('invalid noise floor')
 events={}
 for f in frames:
  t,e,repeat,measure=f
  # The device event counter wraps; group only successive events, and keep a 1.3-second boundary.
  idx=len(events)-1
  last=events.get(idx)
  if last is None or last['event']!=e or t-last['last_s']>1.3:
   idx+=1;last={'event':e,'last_s':t,'frames':{}};events[idx]=last
  if repeat not in last['frames']:
   last['frames'][repeat]=measure;last['last_s']=t
 rows=[]
 for e in events.values():
  x=list(e['frames'].values())
  p=statistics.median(v['power_p90_adc2'] for v in x)
  # Linear raw ADC power with idle noise floor subtracted, relative units only.
  signal=max(0.,p-noise)
  rows.append({'repeat_count':len(x),'clip_max':max(v['clip_fraction'] for v in x),'signal_adc2':signal,'peak_to_idle_db':10*math.log10(p/noise) if p>0 else None})
 reason=[]
 if expected<MIN_PRESS:reason.append('fewer than 10 planned presses')
 if len(rows)!=expected:reason.append('not all planned presses decoded exactly once')
 if any(r['repeat_count']!=4 for r in rows):reason.append('not every decoded press has four repeats')
 if any(r['clip_max']>=CLIP_LIMIT for r in rows):reason.append('ADC clipping in decoded burst')
 if any(r['signal_adc2']<=0 or (r['peak_to_idle_db'] or 0)<10 for r in rows):reason.append('signal too near idle noise floor')
 return {'expected_presses':expected,'decoded_presses':len(rows),'complete_presses':sum(r['repeat_count']==4 for r in rows),'clip_max':max((r['clip_max'] for r in rows),default=0.),'noise_adc2':noise,'events':rows,'median_signal_adc2':statistics.median(r['signal_adc2'] for r in rows) if rows else None,'valid_for_comparison':not reason,'quality_failures':reason}
def capture_snapshot(path):
 st=path.stat()
 return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
def require_unchanged_capture(path,original):
 try:
  current=capture_snapshot(path)
 except OSError as exc:
  raise ValueError('capture changed during analysis; finish recording and retry') from exc
 if current!=original:
  raise ValueError('capture changed during analysis; finish recording and retry')
def analyze(path,buzzer,expected):
 path=Path(path);original=capture_snapshot(path)
 raw=np.memmap(path,dtype=np.int8,mode='r')
 require_unchanged_capture(path,original)
 if len(raw)<2*RATE or len(raw)%20:raise ValueError('capture truncated or too short')
 # Sample a fixed evenly distributed subset for robust idle floor (presses occupy a small fraction).
 step=max(1,len(raw)//2//200000)
 values=np.asarray(raw.reshape(-1,2)[::step],dtype=np.float32);noise=max(1.,float(np.median((values*values).sum(axis=1))))
 counter=analyze_file(path);require_unchanged_capture(path,original);frames=[];other_ids=set();other_crc_frames=0
 for t,i,e,repeat in counter.frames:
  if i==buzzer:
   frames.append((t,e,repeat,frame_measure(raw,t)))
  else:
   other_ids.add(int(i));other_crc_frames+=1
 out=summarize(frames,expected,noise)
 # This is an isolated single-buzzer quality comparison, not the multi-ID RF test.
 # A decoded foreign transmitter can contaminate the relative power estimate.
 out.update(other_ids=sorted(other_ids),other_crc_frames=other_crc_frames)
 if other_crc_frames:
  out['valid_for_comparison']=False
  out['quality_failures'].append('foreign CRC-valid buzzer frames in isolated capture')
 require_unchanged_capture(path,original)
 digest=sha_file(path)
 require_unchanged_capture(path,original)
 out.update(capture=path.name,bytes=original[2],sha256=digest,id=buzzer,sample_rate=RATE,center_hz=CENTER,absolute_power_calibrated=False,rx_only=True)
 return out
SETUP_KEYS=('receiver','antenna','distance_cm','orientation_deg','lna_db','vga_db','amp','frequency_hz','sample_rate','bandwidth_hz','position_fixed','same_battery_state')
def finite_number(v):
 if type(v) not in (int,float):return False
 try:return math.isfinite(v)
 except OverflowError:return False
def compare(before,after,config):
 reason=[]
 if not isinstance(config,dict):
  reason.append('setup must be an object');config={}
 phases={}
 for phase in ('before','after'):
  cfg=config.get(phase)
  if not isinstance(cfg,dict):
   reason.append(phase+': setup must be an object');cfg={}
  phases[phase]=cfg
  for key in ('receiver','antenna'):
   v=cfg.get(key)
   if not isinstance(v,str) or not v.strip():reason.append(phase+': actual receiver and antenna labels required')
  distance=cfg.get('distance_cm');angle=cfg.get('orientation_deg')
  if not finite_number(distance) or distance<=0:reason.append(phase+': finite positive measured distance required')
  if not finite_number(angle) or not 0<=angle<360:reason.append(phase+': measured orientation must be 0 to less than 360 degrees')
  # HackRF RX IF gain is 0..40 in steps of 8, baseband 0..62 in steps of 2.
  for key,allowed in (('lna_db',range(0,41,8)),('vga_db',range(0,63,2))):
   v=cfg.get(key)
   if type(v) is not int or v not in allowed:reason.append(phase+': invalid '+key)
  if cfg.get('position_fixed') is not True or cfg.get('same_battery_state') is not True:reason.append(phase+': fixed position and comparable battery required')
  for key,value in (('frequency_hz',CENTER),('sample_rate',RATE),('bandwidth_hz',1750000),('amp',0)):
   if type(cfg.get(key)) is not int or cfg.get(key)!=value:reason.append(phase+': capture settings differ from decoder: '+key)
 for k in SETUP_KEYS:
  if k not in phases['before'] or k not in phases['after'] or phases['before'][k]!=phases['after'][k]:
   reason.append('setup mismatch or missing: '+k)
 if before['id']!=after['id']:reason.append('different buzzer IDs')
 if before['sha256']==after['sha256']:reason.append('same capture cannot represent before and after')
 if before['expected_presses']!=after['expected_presses']:reason.append('planned press counts differ')
 for phase,d in [('before',before),('after',after)]:
  if not d['valid_for_comparison']:reason.extend(phase+': '+q for q in d['quality_failures'])
 if reason:return {'valid_for_comparison':False,'reasons':reason,'change_db':None,'absolute_power_calibrated':False,'before':before,'after':after}
 a,b=before['median_signal_adc2'],after['median_signal_adc2']
 if not a or not b:raise ValueError('nonpositive comparison power')
 delta=10*math.log10(b/a)
 return {'valid_for_comparison':True,'change_db':delta,'power_ratio':b/a,'loss_db':-delta,'absolute_power_calibrated':False,'before':before,'after':after,'note':'Relative receiver measurement only. Repeat at representative hall positions; no RF range or transmitter EIRP inferred.'}
def load_setup(path):
 def unique(pairs):
  out={}
  for k,v in pairs:
   if k in out:raise ValueError('duplicate setup field: '+k)
   out[k]=v
  return out
 def nonfinite(v):raise ValueError('nonfinite setup number: '+v)
 return json.loads(Path(path).read_text(encoding='utf-8-sig'),object_pairs_hook=unique,parse_constant=nonfinite)
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--id',type=int,required=True);ap.add_argument('--presses',type=int,default=10);ap.add_argument('--before',type=Path,required=True);ap.add_argument('--after',type=Path);ap.add_argument('--setup',type=Path);ap.add_argument('--output',type=Path,required=True)
 a=ap.parse_args();assert 1<=a.id<=255
 if a.output.exists():raise FileExistsError(a.output)
 b=analyze(a.before,a.id,a.presses)
 if a.after:
  if not a.setup:raise ValueError('before/after setup JSON required')
  c=compare(b,analyze(a.after,a.id,a.presses),load_setup(a.setup))
 else:c={'kind':'single-capture quality check','before':b,'valid_for_comparison':False,'change_db':None,'reason':'after capture missing'}
 with a.output.open('x',encoding='utf-8') as f:json.dump(c,f,indent=2,ensure_ascii=False)
 print(json.dumps({k:v for k,v in c.items() if k not in ('before','after')},ensure_ascii=False))
if __name__=='__main__':main()
