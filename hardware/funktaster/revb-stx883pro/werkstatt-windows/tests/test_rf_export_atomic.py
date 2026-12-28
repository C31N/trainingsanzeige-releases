"""Synthetic RF-report publication regression; no hardware or real capture."""
import json,re,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock
from app import App
import rf
class Status:
 def __init__(self):self.value='old'
 def set(self,v):self.value=v
 def get(self):return self.value
def fixture():
 a=App.__new__(App);a.status=Status();a.rx_session={'mode':'replay','source':'synthetic','state':'complete'};a.plan={2:1,3:1};a.counter=rf.Counters()
 a.counter.add([(1+j*.01,2,7,j) for j in range(4)])
 return a
class RFExportAtomic(unittest.TestCase):
 def test_success_new_file_same_schema(self):
  with tempfile.TemporaryDirectory() as td:
   out=Path(td)/'report.json';a=fixture()
   with patch('app.filedialog.asksaveasfilename',return_value=str(out)) as dialog,patch('app.messagebox.showerror') as error:
    a.export()
   error.assert_not_called();data=json.loads(out.read_text(encoding='utf-8'))
   self.assertEqual(set(data),{'created','capture','plan','summary','frames','rx_only','absolute_power_calibrated','slot_plan','acceptance'})
   self.assertEqual(data['capture'],a.rx_session);self.assertEqual(data['plan'],{'2':1,'3':1});self.assertEqual(data['summary'],a.counter.summary())
   self.assertEqual(data['frames'],[list(f) for f in a.counter.frames]);self.assertTrue(data['rx_only']);self.assertFalse(data['absolute_power_calibrated'])
   self.assertRegex(dialog.call_args.kwargs['initialfile'],r'^Buzzer-Pruefbericht-\d{8}-\d{6}-\d{6}\.json$')
   self.assertIn('gespeichert',a.status.get());self.assertEqual(list(Path(td).iterdir()),[out])
 def test_existing_file_never_overwritten(self):
  with tempfile.TemporaryDirectory() as td:
   out=Path(td)/'report.json';old=b'prior synthetic evidence';out.write_bytes(old);a=fixture()
   with patch('app.filedialog.asksaveasfilename',return_value=str(out)),patch('app.messagebox.showerror') as error:
    a.export()
   self.assertEqual(out.read_bytes(),old);error.assert_called_once();self.assertIn('nicht gespeichert',a.status.get());self.assertEqual(list(Path(td).iterdir()),[out])
 def test_partial_write_failure_no_incomplete_report(self):
  with tempfile.TemporaryDirectory() as td:
   out=Path(td)/'report.json';a=fixture()
   def partial(path,*args,**kwargs):path.write_bytes(b'{"partial":');raise OSError('synthetic disk failure')
   with patch('app.filedialog.asksaveasfilename',return_value=str(out)),patch('app.messagebox.showerror') as error,patch.object(Path,'write_text',partial):
    a.export()
   error.assert_called_once();self.assertIn('nicht gespeichert',a.status.get());self.assertEqual(list(Path(td).iterdir()),[])
 def test_racing_destination_never_replaced(self):
  with tempfile.TemporaryDirectory() as td:
   out=Path(td)/'report.json';a=fixture();old=b'concurrent synthetic evidence'
   def race(path,*args,**kwargs):
    out.write_bytes(old);path.write_bytes(b'{"completed":true}')
   with patch('app.filedialog.asksaveasfilename',return_value=str(out)),patch('app.messagebox.showerror') as error,patch.object(Path,'write_text',race):
    a.export()
   error.assert_called_once();self.assertEqual(out.read_bytes(),old);self.assertEqual(list(Path(td).iterdir()),[out]);self.assertIn('nicht gespeichert',a.status.get())
 def test_cancel_no_write(self):
  a=fixture()
  with patch('app.filedialog.asksaveasfilename',return_value=''),patch('app.messagebox.showerror') as error,patch('app.write_json_report') as write:
   a.export()
  error.assert_not_called();write.assert_not_called();self.assertEqual(a.status.get(),'old')
if __name__=='__main__':unittest.main()
