import time,tkinter as tk,unittest,hashlib,os
from pathlib import Path
from unittest.mock import patch
from app import App
from verguss_panel import summarize_text,write_report
from tempfile import TemporaryDirectory
import json
from test_vergleich import Test
from verguss_vergleich import compare
class UI(unittest.TestCase):
 def setUp(self):
  self.root=tk.Tk();self.root.withdraw();self.app=App(self.root);self.panel=self.app.verguss;self.root.update_idletasks()
 def tearDown(self):
  self.app.close()
 def pump(self,limit=60):
  end=time.monotonic()+limit
  while self.panel.busy and time.monotonic()<end:
   self.root.update();time.sleep(.03)
  self.assertFalse(self.panel.busy)
 def test_new_panel_geometry(self):
  self.assertEqual(len(self.app.notebook.tabs()),6)
  for tab in (self.app.rx,self.app.program,self.app.project,self.app.acceptance,self.app.verguss_tab,self.app.collision_tab):
   self.app.notebook.select(tab);self.root.update_idletasks()
  self.assertEqual(str(self.panel.save_button['state']),'disabled')
  for size in ('890x650','1250x860'):
   self.root.geometry(size);self.root.update_idletasks()
   self.assertLessEqual(self.panel.parent.winfo_reqwidth(),850)
 def test_live_entry_real_readonly(self):
  if not os.environ.get('WFD_VERGUSS_IQ_TEST_FILE'):self.skipTest('Optional validated hardware capture not supplied')
  p=Path(os.environ['WFD_VERGUSS_IQ_TEST_FILE'])
  self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),'a6ed6f13335248867fb85bfa1ba90ffd557ff61826dc944452486042d094608b')
  self.panel.before.set(str(p));self.panel.ident.set('2')
  self.panel.run_button.invoke();self.pump()
  self.assertEqual(self.panel.result['before']['decoded_presses'],3)
  self.assertEqual(self.panel.result['before']['complete_presses'],3)
  self.assertAlmostEqual(self.panel.result['before']['clip_max'],.29525)
  self.assertIsNone(self.panel.result['change_db']);self.assertIn('Keine belastbare',self.panel.status.get())
  self.panel.ident.set('3');self.assertIsNone(self.panel.result);self.assertEqual(str(self.panel.save_button['state']),'disabled')
 def test_valid_synthetic_display(self):
  case=Test();case.setUp();r=compare(case.data(),case.data(.5,hash='two'),case.config)
  caption,lines,ok=summarize_text(r);self.assertTrue(ok);self.assertIn('-3.01 dB',caption)
  self.panel.busy=True
  self.panel.results.put(('ok',r));self.panel.poll();self.assertEqual(str(self.panel.save_button['state']),'normal')
  self.panel.setup.set('changed');self.assertEqual(str(self.panel.save_button['state']),'disabled')
 def test_atomic_save_no_overwrite(self):
  with TemporaryDirectory() as tmp:
   p=Path(tmp)/'proof.json'
   write_report(p,{'valid_for_comparison':False,'change_db':None})
   self.assertEqual(json.loads(p.read_text()),{'valid_for_comparison':False,'change_db':None})
   with self.assertRaises(FileExistsError):write_report(p,{'new':True})
   self.assertEqual(len(list(Path(tmp).iterdir())),1)
   self.assertFalse(json.loads(p.read_text())['valid_for_comparison'])
if __name__=='__main__':unittest.main()
