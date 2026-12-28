"""Local-only replay file selection and read completion contract."""
import tempfile,unittest,queue,threading,os
from pathlib import Path
from unittest.mock import patch,MagicMock
from app import App
import rf
class Var:
    def __init__(self,v):self.v=v
    def get(self):return self.v
    def set(self,v):self.v=v
class ReplayInputTests(unittest.TestCase):
    def make_app(self):
        a=App.__new__(App);a.rx_active=False;a.program_active=False;a.rx_stop=threading.Event()
        a.counter=rf.Counters();a.counter.add([(3,2,7,r) for r in range(4)])
        a.plan={2:1};a.status=Var('old pass');a.refresh=MagicMock();a.rx_session={'state':'complete','source':'prior synthetic'}
        a.rx_state=MagicMock();a.messages=queue.Queue();a.rx_process=None
        return a
    def rejected(self,path):
        a=self.make_app();prior=a.rx_session
        with patch('app.filedialog.askopenfilename',return_value=str(path)),patch('app.threading.Thread') as thread,patch('app.messagebox.showerror') as error:
            a.replay()
        error.assert_called_once();thread.assert_not_called();self.assertIs(a.rx_session,prior);self.assertEqual(a.counter.row(2),(1,4,1));self.assertEqual(a.plan,{2:1})
    def test_empty_selection_preserves_previous_session(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'empty.iq';p.touch();self.rejected(p)
    def test_missing_selection_preserves_previous_session(self):
        with tempfile.TemporaryDirectory() as td:self.rejected(Path(td)/'missing.iq')
    def test_directory_selection_preserves_previous_session(self):
        with tempfile.TemporaryDirectory() as td:self.rejected(td)
    def test_odd_selection_preserves_previous_session(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'odd.iq';p.write_bytes(b'0');self.rejected(p)
    def test_unreadable_selection_preserves_previous_session(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'blocked.iq';p.write_bytes(b'00')
            with patch('app.os.open',side_effect=PermissionError('synthetic unreadable file')):self.rejected(p)
    def test_valid_selection_starts_new_replay(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'valid.iq';p.write_bytes(b'00');a=self.make_app()
            with patch('app.filedialog.askopenfilename',return_value=str(p)),patch('app.threading.Thread') as thread,patch('app.messagebox.showerror') as error:a.replay()
            error.assert_not_called();thread.return_value.start.assert_called_once();self.assertEqual(a.rx_session['source'],p.name);self.assertEqual(a.counter.row(2),(0,0,0))
    def test_actual_picker_worker_binding_rejects_replaced_input(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'selected.iq';p.write_bytes(b'00');a=self.make_app()
            with patch('app.filedialog.askopenfilename',return_value=str(p)),patch('app.threading.Thread') as thread:a.replay()
            args=thread.call_args.kwargs['args'];p.write_bytes(b'0000')
            stream=MagicMock();stream.push.return_value=([],None);stream.flush.return_value=([],None)
            with patch('app.rf.Stream',return_value=stream):a.worker(*args)
            self.assertEqual(a.messages.get_nowait()[1][0],'failed');stream.push.assert_not_called()
    def worker(self,path,mutate=None):
        a=self.make_app()
        # No actual RF decode/experiment: only test worker file I/O and terminal status.
        stream=MagicMock();stream.push.side_effect=lambda data:(mutate() if mutate else None) or ([],None);stream.flush.return_value=([],None)
        with patch('app.rf.Stream',return_value=stream):a.worker(None,path)
        return a.messages.get_nowait(),stream
    def test_worker_empty_race_no_completed_claim(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'empty.iq';p.touch();result,stream=self.worker(p)
            self.assertEqual(result[1][0],'failed');stream.push.assert_not_called()
    def test_worker_odd_race_no_completed_claim(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'odd.iq';p.write_bytes(b'0');result,stream=self.worker(p)
            self.assertEqual(result[1][0],'failed');stream.push.assert_not_called()
    def test_worker_truncated_after_first_read_not_complete(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'changed.iq';p.write_bytes(b'0'*400002)
            changed=False
            def truncate():
                nonlocal changed
                if not changed:
                    with p.open('r+b') as f:f.truncate(400000)
                    changed=True
            result,stream=self.worker(p,truncate)
            self.assertEqual(result[1][0],'failed');self.assertTrue(changed)
    def test_worker_valid_file_complete(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'valid.iq';p.write_bytes(b'00');result,stream=self.worker(p)
            self.assertEqual(result[1][0],'complete');stream.push.assert_called_once_with(b'00')
if __name__=='__main__':unittest.main()
