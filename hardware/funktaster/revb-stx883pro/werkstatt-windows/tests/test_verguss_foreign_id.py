import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import verguss_vergleich as v
from verguss_panel import summarize_text

class ForeignID(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory()
  self.addCleanup(self.temp.cleanup)
  self.root=Path(self.temp.name)
  # Small artificial files only. Decoder and measured ADC power are substituted
  # at their contract boundary to test the actual analyze/compare selection behavior.
  self.paths=[self.root/'synthetic-before.iq',self.root/'synthetic-after.iq']
  for i,p in enumerate(self.paths):
   with p.open('wb') as f:f.write(bytes([i]));f.truncate(2*v.RATE)
  self.measure={'power_p90_adc2':10000.,'clip_fraction':0.}
  settings={'receiver':'test','antenna':'test','distance_cm':100,'orientation_deg':0,'lna_db':16,'vga_db':16,'amp':0,'frequency_hz':v.CENTER,'sample_rate':v.RATE,'bandwidth_hz':1750000,'position_fixed':True,'same_battery_state':True}
  self.config={'before':settings,'after':copy.deepcopy(settings)}
  self.normal=[(0.03+e*.08+j*.001,2,e,j) for e in range(10) for j in range(4)]
 def analyze(self,index,extra=()):
  with patch.object(v,'analyze_file',return_value=SimpleNamespace(frames=sorted(self.normal+list(extra)))),patch.object(v,'frame_measure',new=lambda *args: self.measure):
   return v.analyze(self.paths[index],2,10)
 def test_control_clear(self):
  a,b=self.analyze(0),self.analyze(1)
  self.assertTrue(v.compare(a,b,self.config)['valid_for_comparison'])
  self.assertEqual(a['decoded_presses'],10)
  self.assertEqual(a['complete_presses'],10)
 def test_foreign_before(self):
  a,b=self.analyze(0,[(.05,3,1,0)]),self.analyze(1)
  self.assertFalse(a['valid_for_comparison'])
  self.assertEqual(a['other_ids'],[3])
  self.assertEqual(a['other_crc_frames'],1)
  result=v.compare(a,b,self.config);self.assertIsNone(result['change_db']);self.assertFalse(result['valid_for_comparison'])
  title,rows,valid=summarize_text(result);self.assertFalse(valid);self.assertIn('Keine belastbare',title);self.assertIn('3',' '.join(rows));self.assertIn('Fremd-ID',' '.join(rows))
 def test_foreign_after_multiple(self):
  a,b=self.analyze(0),self.analyze(1,[(.08,9,1,0),(.09,3,2,2),(.1,9,1,1)])
  self.assertFalse(b['valid_for_comparison']);self.assertEqual(b['other_ids'],[3,9]);self.assertEqual(b['other_crc_frames'],3)
  result=v.compare(a,b,self.config);self.assertIsNone(result['change_db']);self.assertFalse(result['valid_for_comparison'])
  self.assertEqual(b['complete_presses'],10)
  _,rows,valid=summarize_text(result);self.assertFalse(valid);self.assertIn('3, 9',' '.join(rows))
if __name__=='__main__':unittest.main()
