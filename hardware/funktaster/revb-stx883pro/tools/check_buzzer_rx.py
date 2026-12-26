import argparse, json, pathlib, hashlib, numpy as np
import sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"firmware-nine-slot"/"tools"))
from receiver_diamex5_reference import DiamexStreamDecoder
RATE=2_000_000; CENTER=434_100_000; BLOCK=10
def envelope(path):
    raw=np.memmap(path,dtype=np.int8,mode='r')
    assert raw.size%2==0
    size=raw.size//(2*BLOCK)
    out=np.empty(size,dtype=np.float32)
    for begin in range(0,size,100000):
        end=min(size,begin+100000)
        v=np.asarray(raw[2*BLOCK*begin:2*BLOCK*end],dtype=np.float32).reshape(-1,BLOCK,2)
        out[begin:end]=np.mean(np.sum(v*v,axis=2),axis=1)
    return raw,out
def stats(x):
    return [float(v) for v in np.percentile(x,[10,50,90,95,99,99.5,99.9,100])]
def scan(env,gap,thr,expected):
    high=env>thr
    change=np.flatnonzero(high[1:]!=high[:-1])+1
    # Merge short impulsive changes without changing the order of settled RF edges.
    # A true DIAMEX bit is roughly 100 us; 10 us excursions are noise.
    starts=np.r_[0,change,len(high)]
    stable=np.diff(starts)>=gap
    if not np.all(stable):
        for k in np.flatnonzero(~stable):
            high[starts[k]:starts[k+1]]=high[max(0,starts[k]-1)]
    change=np.flatnonzero(high[1:]!=high[:-1])+1
    dec=DiamexStreamDecoder(); hits=[]
    for i in range(1,len(change)):
        duration=(change[i]-change[i-1])*BLOCK*1e6/RATE
        if duration<10:continue
        code=dec.feed(duration)
        if code and dec.last_packet is not None and dec.last_event and dec.last_packet[2]==expected:
            hits.append({'end_s':float(change[i]*BLOCK/RATE),'id':expected,
                         'event':int(dec.last_packet[3]),'repeat':int(dec.last_packet[4]),
                         'crc_valid':True,'unit_us':round(dec.unit,2)})
    return hits
def analyze(path,background,expected):
    raw,y=envelope(path);_,noise=envelope(background)
    q=stats(y);n=stats(noise)
    floor=max(n[1],1.0);peak=q[-2]
    thresholds=sorted(set([round(v,1) for v in [max(n[4]*1.3,floor*2),max(n[5]*1.5,floor*3),max(n[6]*1.4,floor*4),
                max(floor*2,peak*.12),max(floor*2,peak*.25),max(floor*2,peak*.45),max(floor*2,peak*.65)] if v>floor]))
    matches=[];best=[]
    for thr in thresholds:
        for gap in (2,3,4):
            h=scan(y,gap,thr,expected)
            matches.append({'threshold':thr,'min_gap_us':gap*BLOCK*1e6/RATE,'frames':len(h)})
            if len(h)>len(best):best=h
    # Window around decoded preamble/payload or strongest target burst for an uncalibrated carrier estimate.
    samples=8192
    if best:
        pos=int((best[0]['end_s']-0.007)*RATE)
    else:
        pos=int(np.argmax(y)*BLOCK)
    pos=max(0,min(pos,raw.size//2-samples))
    x=np.asarray(raw[2*pos:2*(pos+samples)],dtype=np.float32).reshape(-1,2)
    z=(x[:,0]+1j*x[:,1])*np.hanning(samples)
    p=np.abs(np.fft.fftshift(np.fft.fft(z)))
    freq=np.fft.fftshift(np.fft.fftfreq(samples,1/RATE))+CENTER
    valid=(freq>433_600_000)&(freq<434_050_000)
    k=np.argmax(np.where(valid,p,-1));carrier=round(float(freq[k]))
    groups=[]
    for v in best:
        if not groups or v['end_s']-groups[-1][-1]['end_s']>1.3:groups.append([v])
        else:groups[-1].append(v)
    return {'capture':path.name,'bytes':path.stat().st_size,'duration_s':round(raw.size/(2*RATE),6),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'expected_id':expected,'noise_power_percentiles':n,'capture_power_percentiles':q,
            'carrier_estimate_hz':carrier,'carrier_verified_by_crc':bool(best),'frames':best,'groups':[[z['repeat'] for z in group] for group in groups],
            'threshold_trials':matches,'absolute_power_calibrated':False,'rx_only':True}
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('capture',type=pathlib.Path);ap.add_argument('background',type=pathlib.Path);ap.add_argument('expected',type=int,choices=[2,3]);ap.add_argument('output',type=pathlib.Path);args=ap.parse_args()
    res=analyze(args.capture,args.background,args.expected)
    args.output.write_text(json.dumps(res,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in res.items() if k!='threshold_trials'},indent=2))
