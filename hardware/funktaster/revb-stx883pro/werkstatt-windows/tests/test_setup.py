import copy,unittest,math
from test_vergleich import Test
from verguss_vergleich import compare,load_setup
from tempfile import TemporaryDirectory
from pathlib import Path
class StrictSetup(Test):
 def test_invalid_equal_settings(self):
  for key,val in [('distance_cm',True),('distance_cm',float('inf')),('distance_cm',10**400),('orientation_deg',None),('orientation_deg',-10),('orientation_deg',float('inf')),('orientation_deg',360),('orientation_deg',10**400),('receiver',''),('antenna','  '),('lna_db',17),('vga_db',65),('lna_db',False),('vga_db',16.0),('amp',False),('frequency_hz',434100000.0)]:
   with self.subTest(key=key,value=val):
    cfg=copy.deepcopy(self.config)
    cfg['before'][key]=cfg['after'][key]=val
    self.assertFalse(compare(self.data(),self.data(hash='two'),cfg)['valid_for_comparison'])
 def test_setup_object_required(self):
  for cfg in ({'before':None,'after':{}}, {'before':[],'after':{}}, []):
   with self.subTest(cfg=cfg):
    self.assertFalse(compare(self.data(),self.data(hash='two'),cfg)['valid_for_comparison'])
 def test_bad_json(self):
  with TemporaryDirectory() as d:
   p=Path(d)/'setup.json'
   for v in ('{"before":{},"before":{}}','{"before":{"lna_db":16,"lna_db":8}}','{"before":{"distance_cm":Infinity}}','{"before":{"distance_cm":NaN}}'):
    p.write_text(v)
    with self.assertRaises(ValueError):load_setup(p)
   p.write_text('{"before":{"distance_cm":100.5}}')
   self.assertEqual(load_setup(p)['before']['distance_cm'],100.5)
if __name__=='__main__':unittest.main()
