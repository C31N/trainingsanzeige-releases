import copy,math,unittest
import numpy as np
from verguss_vergleich import frame_measure,summarize,compare,RATE,CENTER
class Test(unittest.TestCase):
 def setUp(self):
  self.settings={'receiver':'test','antenna':'test','distance_cm':100,'orientation_deg':0,'lna_db':16,'vga_db':16,'amp':0,'frequency_hz':CENTER,'sample_rate':RATE,'bandwidth_hz':1750000,'position_fixed':True,'same_battery_state':True}
  self.config={'before':self.settings,'after':copy.deepcopy(self.settings)}
 def data(self,scale=1,clipping=0,count=10,complete=True,uid=2,hash='one'):
  events=[]
  for i in range(count):
   for j in range(4 if complete else 3):
    t=2*i+j*.06
    events.append((t,i%256,j,{'power_p90_adc2':100+10000*scale,'clip_fraction':clipping}))
  return {**summarize(events,10,100),'id':uid,'sha256':hash}
 def test_half_power(self):
  q=compare(self.data(),self.data(.5,hash='two'),self.config);self.assertTrue(q['valid_for_comparison']);self.assertAlmostEqual(q['change_db'],-3.0102999566)
 def test_unchanged(self):
  self.assertAlmostEqual(compare(self.data(),self.data(hash='two'),self.config)['change_db'],0)
 def test_clipping(self):
  self.assertIsNone(compare(self.data(clipping=.01),self.data(hash='two'),self.config)['change_db'])
 def test_missing_press(self):
  self.assertFalse(compare(self.data(count=9),self.data(hash='two'),self.config)['valid_for_comparison'])
 def test_partial_repeat(self):
  self.assertFalse(compare(self.data(complete=False),self.data(hash='two'),self.config)['valid_for_comparison'])
 def test_different_id(self):
  self.assertFalse(compare(self.data(),self.data(uid=3,hash='two'),self.config)['valid_for_comparison'])
 def test_repeat_capture(self):
  self.assertFalse(compare(self.data(),self.data(),self.config)['valid_for_comparison'])
 def test_changed_gain(self):
  self.config['after']['vga_db']=20;self.assertFalse(compare(self.data(),self.data(hash='two'),self.config)['valid_for_comparison'])
 def test_missing_setting(self):
  self.config['after'].pop('antenna');self.assertFalse(compare(self.data(),self.data(hash='two'),self.config)['valid_for_comparison'])
 def test_frame_measure(self):
  a=np.zeros(int(RATE*.02*2),np.int8);a[-100:]=127
  q=frame_measure(a,.02);self.assertGreater(q['clip_fraction'],0)
 def test_bounds(self):
  self.assertRaises(ValueError,frame_measure,np.zeros(10,np.int8),.02)
 def test_low_snr(self):
  self.assertFalse(compare(self.data(.001),self.data(hash='two'),self.config)['valid_for_comparison'])
if __name__=='__main__':unittest.main()
