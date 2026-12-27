import json,os,time,threading,tkinter as tk,unittest
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
from app import App
from collision_timing import diagnose

def ref(i):return [(1+event*2+dt,i,event,rep) for event in range(3) for rep,dt in enumerate((0,.084,.381,.732))]
def group(i,base,reps):return [(base+dt,i,9,r) for r,dt in enumerate((0,.084,.381,.732)) if r in reps]
class PanelTests(unittest.TestCase):
 def setUp(self):self.root=tk.Tk();self.root.withdraw();self.app=App(self.root);self.panel=self.app.collision;self.root.update_idletasks()
 def tearDown(self):self.panel.busy=False;self.app.close()
 def pump(self,limit=60):
  end=time.monotonic()+limit
  while self.panel.busy and time.monotonic()<end:self.root.update();time.sleep(.03)
  self.assertFalse(self.panel.busy)
 def test_tab_geometry_and_no_save_before_analysis(self):
  self.assertEqual(len(self.app.notebook.tabs()),6);self.app.notebook.select(self.app.collision_tab);self.root.update_idletasks();self.assertEqual(str(self.panel.save_button['state']),'disabled');self.assertEqual(str(self.panel.run_button['state']),'disabled');self.assertLessEqual(self.panel.parent.winfo_reqwidth(),850)
 def test_mocked_read_only_result_and_stale_clear(self):
  model=diagnose([ref(2),ref(3)],group(2,5,range(4))+group(3,5.010,{2,3}));self.panel.references=('a.iq','b.iq');self.panel.joint='joint.iq';self.panel.invalidate();
  with patch('collision_panel.diagnose_files',return_value=model):self.panel.start();self.pump()
  self.assertEqual(len(self.panel.table.get_children()),2);self.assertEqual(self.panel.result['overlap_candidates'],2);self.assertEqual(str(self.panel.save_button['state']),'normal');self.panel.table.selection_set('0');self.panel.draw();self.assertGreater(len(self.panel.canvas.find_all()),4);self.panel.invalidate();self.assertIsNone(self.panel.result);self.assertEqual(str(self.panel.save_button['state']),'disabled')
 def test_while_reading_other_tabs_blocked(self):
  event=threading.Event();model=diagnose([ref(2),ref(3)],group(2,5,range(4))+group(3,5.010,{2,3}));self.panel.references=('a.iq','b.iq');self.panel.joint='joint.iq';self.app.notebook.select(self.app.collision_tab)
  def fake(*_):event.wait(2);return model
  with patch('collision_panel.diagnose_files',side_effect=fake):
   self.panel.start();self.assertTrue(self.panel.busy);self.assertTrue(all(self.app.notebook.tab(t,'state')=='disabled' for t in self.app.notebook.tabs() if str(t)!=str(self.app.collision_tab)));event.set();self.pump()
  self.assertTrue(all(self.app.notebook.tab(t,'state')=='normal' for t in self.app.notebook.tabs()))
 def test_error_no_stale_result(self):
  self.panel.references=('a.iq',);self.panel.joint='joint.iq';self.panel.invalidate();
  with patch('collision_panel.diagnose_files',side_effect=ValueError('bad input')):self.panel.start();self.pump()
  self.assertIsNone(self.panel.result);self.assertEqual(str(self.panel.save_button['state']),'disabled');self.assertIn('fehlgeschlagen',self.panel.status.get())
 def test_actual_local_captures_optional(self):
  directory=os.environ.get('WFD_COLLISION_REAL_CAPTURE_DIR')
  if not directory:self.skipTest('Optional existing IQ captures not supplied')
  d=Path(directory);self.panel.references=(str(d/'buzzer2-01.iq'),str(d/'buzzer3-01.iq'));self.panel.joint=str(d/'buzzer23-01.iq');self.panel.start();self.pump(150);self.assertIsNotNone(self.panel.result);self.assertEqual(self.panel.result['overlap_candidates'],5);self.assertEqual(len(self.panel.table.get_children()),5);self.assertTrue(self.panel.result['model_only']);self.assertFalse(self.panel.result['actual_missing_sender_crc_confirmed'])
if __name__=='__main__':unittest.main()
