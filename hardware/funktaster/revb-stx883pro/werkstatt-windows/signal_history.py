"""Bounded relative-power display with real decoded packet times."""
from collections import deque
import math,colorsys
import numpy as np
class SignalHistory:
    def __init__(self,max_seconds=120):
        self.max_seconds=max_seconds;self.chunks=deque()
    def clear(self):self.chunks.clear()
    def add(self,start,end,values):
        if len(values)==0 or end<=start:return
        self.chunks.append((float(start),float(end),np.asarray(values,dtype=np.float32).copy()))
        cutoff=end-self.max_seconds
        while self.chunks and self.chunks[0][1]<=cutoff:self.chunks.popleft()
    def bounds(self):
        return (self.chunks[0][0],self.chunks[-1][1]) if self.chunks else (0.,0.)
    def window(self,seconds=None,position=100):
        a,b=self.bounds()
        if not seconds or b-a<=seconds:return a,b
        end=a+seconds+(b-a-seconds)*max(0,min(100,position))/100
        return end-seconds,end
    def peaks(self,a,b,width):
        if b<=a or width<=0:return []
        out=np.full(width,-np.inf,dtype=np.float32)
        for start,end,vals in self.chunks:
            if end<a or start>b:continue
            n=len(vals);dt=(end-start)/n
            lo=max(0,int(math.ceil((a-start)/dt-.5)))
            hi=min(n,int(math.floor((b-start)/dt-.5))+1)
            if hi<=lo:continue
            t=start+(np.arange(lo,hi)+.5)*dt
            cols=np.clip(((t-a)/(b-a)*width).astype(np.int32),0,width-1)
            np.maximum.at(out,cols,vals[lo:hi])
        return [float(v) if np.isfinite(v) else None for v in out]

BASE_COLORS={1:'#6f42c1',2:'#0875c1',3:'#e56e12',4:'#1b8c5b',5:'#c52e50',6:'#77543a',7:'#748100',8:'#207a80',9:'#505aa6'}
def color_for(i):
    if i in BASE_COLORS:return BASE_COLORS[i]
    r,g,b=colorsys.hsv_to_rgb(((i*0.61803398875)%1),.78,.65)
    return '#%02x%02x%02x'%(int(r*255),int(g*255),int(b*255))


def lane_groups(ids, limit=9):
    """Keep every valid sender ID visible via deterministic groups."""
    if limit < 1: raise ValueError('lane limit must be positive')
    ordered=sorted({i for i in ids if type(i) is int and 1<=i<=255})
    return [ordered[j:j+limit] for j in range(0,len(ordered),limit)] or [[]]

def lane_page(ids,index,limit=9):
    groups=lane_groups(ids,limit)
    index=max(0,min(int(index),len(groups)-1))
    return groups[index],index,len(groups)
