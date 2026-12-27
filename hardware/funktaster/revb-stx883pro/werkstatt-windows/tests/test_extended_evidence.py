from pathlib import Path
import tempfile,unittest
import numpy as np
import rf,programmer
from evidence import evidence
from receiver_diamex5_reference import diamex_v2_packet
class Extended(unittest.TestCase):
 def test_all_246_extended_images(self):
  for i in range(10,256):
   self.assertEqual(len(programmer.logical(programmer.firmware(i,'U4'),1024)),1024)
 def test_readback_identity_not_selected_id(self):
  actual=programmer.logical(programmer.firmware(255,'U4'),1024)
  self.assertEqual(programmer.identify_u4(actual),255)
  self.assertIsNone(programmer.identify_u4(b'\xff'*1024))
 def test_decode_extended_ids(self):
  s=rf.Stream();c=rf.Counters()
  wave=[]
  for i in (10,18,19,255):
   data=diamex_v2_packet(i,i,0,500);pulses=[(0,10000)]+[(s,150) for _ in range(8) for s in (1,0)]+[(1,300),(0,900)]
   for b in data:
    for k in range(7,-1,-1):
     bit=(b>>k)&1;pulses.extend([(1,200 if bit else 100),(0,100 if bit else 200)])
   pulses.append((0,10000))
   for val,us in pulses:wave.append(np.tile(np.array([70 if val else 3,3],dtype=np.int8),int(us*2)).tobytes())
  raw=b''.join(wave)
  for k in range(0,len(raw),400000):
   h,_=s.push(raw[k:k+400000]);c.add(h)
  h,_=s.flush();c.add(h)
  self.assertEqual([c.row(i)[0] for i in (10,18,19,255)],[1]*4)
 def test_no_hall_or_programme_proof_is_not_invented(self):
  with tempfile.TemporaryDirectory() as t:
   c=rf.Counters();c.add([(1,10,1,0)])
   r=evidence(Path(t),10,'B0.10',{'state':'complete'},{10:1},c)
   self.assertEqual([r[k]['status'] for k in ('U1','U4','RF')],['OFFEN','OFFEN','ABWEICHUNG']);self.assertFalse(r['hardware_release'])
   r=evidence(Path(t),10,'B0.10',{'state':'running'},{10:1},c);self.assertEqual(r['RF']['status'],'OFFEN')
if __name__=='__main__':unittest.main()

