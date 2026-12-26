import tempfile,unittest,queue,threading
from pathlib import Path
from unittest.mock import patch,MagicMock
from app import App
import rf
class Var:
 def __init__(self,v):self.v=v
 def get(self):return self.v
 def set(self,v):self.v=v
class SessionTest(unittest.TestCase):
 def app(self):
  a=App.__new__(App);a.rx_active=False;a.program_active=False;a.rx_stop=threading.Event()
  a.counter=rf.Counters();a.counter.add([(3,2,7,r) for r in range(4)])
  a.plan={2:1};a.status=Var('old pass');a.refresh=MagicMock()
  a.rx_state=MagicMock();a.messages=queue.Queue();a.rx_process=None
  return a
 def test_replay_does_not_inherit_previous_pass(self):
  a=self.app()
  with tempfile.TemporaryDirectory() as td:
   f=Path(td)/'sample.iq';f.write_bytes(b'\0\0')
   with patch('app.filedialog.askopenfilename',return_value=str(f)),patch('app.threading.Thread'):
    a.replay()
   self.assertEqual(a.counter.row(2),(0,0,0))
   self.assertEqual(a.plan,{2:1})
 def test_live_does_not_inherit_previous_pass(self):
  a=self.app()
  with tempfile.TemporaryDirectory() as td:
   f=Path(td)/'hackrf_transfer.exe';f.touch();a.tools_vars={'hackrf':Var(str(f))}
   with patch('app.threading.Thread'):a.start_rx()
   self.assertEqual(a.counter.row(2),(0,0,0))
   self.assertEqual(a.plan,{2:1})
 def test_failed_file_not_marked_complete(self):
  a=self.app()
  with tempfile.TemporaryDirectory() as td:
   a.worker(None,Path(td)/'missing.iq')
   self.assertEqual(a.messages.get_nowait()[1][0],'failed')
 def test_stopped_file_not_marked_complete(self):
  a=self.app();a.rx_stop.set()
  with tempfile.TemporaryDirectory() as td:
   f=Path(td)/'sample.iq';f.write_bytes(b'\0\0')
   a.worker(None,f)
   self.assertEqual(a.messages.get_nowait()[1][0],'stopped')
if __name__=='__main__':unittest.main()
