"""Receive-only test bench. Only CRC-valid DIAMEX V2 IDs 1–9 are reported."""
import collections, math, time
from pathlib import Path
import numpy as np
from receiver_diamex5_reference import DiamexStreamDecoder
RATE=2_000_000; CENTER=434_100_000; BLOCK=10; BIN_US=5
def rx_command(exe):
    return [str(exe),'-r','-','-f',str(CENTER),'-s',str(RATE),'-b','1750000','-l','16','-g','16','-a','0','-p','0']
def power_envelope(data):
    v=np.frombuffer(data,dtype=np.int8).astype(np.float32).reshape(-1,BLOCK,2)
    return np.mean(np.sum(v*v,axis=2),axis=1)
def _frames(env,thr,gap,base):
    high=env>thr
    change=np.flatnonzero(high[1:]!=high[:-1])+1
    starts=np.r_[0,change,len(high)]
    for k in np.flatnonzero(np.diff(starts)<gap):
        high[starts[k]:starts[k+1]]=high[max(0,starts[k]-1)]
    change=np.flatnonzero(high[1:]!=high[:-1])+1
    dec=DiamexStreamDecoder()
    for i in range(1,len(change)):
        duration=(change[i]-change[i-1])*BIN_US
        if duration<10:continue
        code=dec.feed(duration)
        if code and dec.last_packet is not None and dec.last_event:
            p=dec.last_packet
            if len(p)==9 and 1<=p[2]<=255 and p[4]<4:
                yield ((base+int(change[i]))*BIN_US/1e6,int(p[2]),int(p[3]),int(p[4]))
class Stream:
    """Process bounded rolling windows; overlap dedupe and CRC gating."""
    def __init__(self):
        self.tail=np.array([],np.float32);self.remainder=b'';self.sample_bins=0
        self.pending=[];self.pending_len=0;self.recent=collections.deque();self.noise=1.0;self.display_bounds=(0.,0.)
    def push(self,raw):
        raw=self.remainder+raw;n=len(raw)//(2*BLOCK)*(2*BLOCK)
        self.remainder=raw[n:]
        if not n:return [],None
        env=power_envelope(raw[:n]);self.pending.append(env);self.pending_len+=len(env)
        if self.pending_len<100_000:return [],None
        return self.flush()
    def flush(self):
        if not self.pending_len:return [],None
        new=np.concatenate(self.pending);self.pending=[];self.pending_len=0
        base=self.sample_bins-len(self.tail);self.sample_bins+=len(new)
        y=np.concatenate((self.tail,new))
        self.tail=y[-30_000:].copy() # 150 ms overlap (one V2 telegram <30 ms).
        floor=max(float(np.median(y)),1.0);self.noise=floor
        peak=float(np.percentile(y,99.5))
        thresholds=sorted(set([round(v,1) for v in [floor*2,floor*4,floor*8,
                    max(floor*2,peak*.12),max(floor*2,peak*.25),max(floor*2,peak*.45),max(floor*2,peak*.65)]]))
        found=[]
        for threshold in thresholds:
            for gap in (2,3):
                found.extend(_frames(y,threshold,gap,base))
        found.sort()
        now=self.sample_bins*BIN_US/1e6
        while self.recent and self.recent[0][0]<now-2:self.recent.popleft()
        out=[]
        for t,ident,event,repeat in found:
            if any((ident,event,repeat)==v[1:] and abs(t-v[0])<0.015 for v in self.recent):continue
            self.recent.append((t,ident,event,repeat));out.append((t,ident,event,repeat))
        # Display-only: 50 us peak envelope, not RF phase or calibrated dBm.
        # Ten 5-us envelope bins per display bin retain short data pulses.
        take=new[:len(new)//10*10]
        start=(self.sample_bins-len(new))*BIN_US/1e6
        self.display_bounds=(start,start+len(take)*BIN_US/1e6)
        db=np.clip(10*np.log10(np.maximum(take.reshape(-1,10).max(axis=1),1)/floor),0,40).astype(np.float32) if len(take) else np.array([],np.float32)
        return out,db
class Counters:
    def __init__(self):
        self.records={i:[] for i in range(1,256)}
        self.frames=[]
    def add(self,frames):
        for t,i,event,rep in frames:
            if i not in self.records:continue
            log=self.records[i];latest=log[-1] if log else None
            if latest is None or latest['event']!=event or t-latest['last']>1.3:
                latest={'event':event,'first':t,'last':t,'repeats':set()};log.append(latest)
            if rep not in latest['repeats']:
                latest['repeats'].add(rep);latest['last']=t;self.frames.append((t,i,event,rep))
    def row(self,i):
        rec=self.records[i]
        return len(rec),sum(len(x['repeats']) for x in rec),sum(len(x['repeats'])==4 for x in rec)
    def summary(self):
        return {str(i):{'events':self.row(i)[0],'frames':self.row(i)[1],'complete_events':self.row(i)[2],
            'expected_frames':4*self.row(i)[0]} for i in self.records}
def analyze_file(path):
    s=Stream();c=Counters()
    with open(path,'rb') as f:
        while raw:=f.read(400_000):
            frames,_=s.push(raw);c.add(frames)
        frames,_=s.flush();c.add(frames)
    return c
