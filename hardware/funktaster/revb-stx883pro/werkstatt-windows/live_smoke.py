import subprocess,pathlib,time
import rf,programmer
p=subprocess.Popen(rf.rx_command(programmer.detect_tools()['hackrf']),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
s=rf.Stream();c=rf.Counters();n=0;t=time.monotonic()
try:
    while n<12_000_000:
        raw=p.stdout.read(400_000)
        if not raw:break
        n+=len(raw);h,_=s.push(raw);c.add(h)
    h,_=s.flush();c.add(h)
finally:
    p.terminate() if p.poll() is None else None
    p.wait(timeout=5);p.stdout.close()
assert n==12_000_000,n
print('LIVE_RX_PASS',n,'bytes, elapsed',round(time.monotonic()-t,2),'seconds, CRC events',sum(c.row(i)[0] for i in range(1,10)))
