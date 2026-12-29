"""Synthetic live process startup checks. No actual USB, subprocess or GUI."""
import tempfile,unittest,queue,threading,io
from pathlib import Path
from unittest.mock import patch,Mock
from app import App
import rf
class Var:
    def __init__(self,v):self.v=v
    def get(self):return self.v
    def set(self,v):self.v=v
class LiveStartup(unittest.TestCase):
    def app(self):
        a=App.__new__(App);a.rx_active=False;a.program_active=False;a.rx_stop=threading.Event();a.counter=rf.Counters();a.counter.add([(3,2,7,r) for r in range(4)]);a.plan={2:1};a.status=Var('old pass');a.refresh=Mock();a.refresh_acceptance=Mock();a.rx_state=Mock();a.messages=queue.Queue();a.rx_process=None;a.root=Mock();a.rx_session=None
        return a
    def start(self,a):
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'hackrf_transfer.exe';f.touch();a.tools_vars={'hackrf':Var(str(f))}
            with patch('app.threading.Thread') as thread:a.start_rx()
            self.assertEqual(thread.call_count,1)
    def worker(self,a,raw=b'',returncode=5,stop='none',raise_on_open=None):
        stream=Mock();stream.push.return_value=([],None);stream.flush.return_value=([],None);stream.display_bounds=(0,0)
        class FakeReader(io.BytesIO):
            def read(self,n):
                b=super().read(n)
                if stop=='on_read' or (stop=='on_eof' and not b):a.rx_stop.set()
                return b
        proc=Mock();proc.stdout=FakeReader(raw);proc.poll.return_value=returncode
        if stop=='before':a.rx_stop.set()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);old=root/'protokolle';old.mkdir();oldfile=old/'old-report.json';oldfile.write_bytes(b'prior evidence')
            def create(*args,**kw):
                if raise_on_open:raise raise_on_open
                if returncode==5:kw['stderr'].write(b'hackrf_open() failed: HackRF not found (-5)\n')
                return proc
            with patch('app.ROOT',root),patch('app.rf.Stream',return_value=stream),patch('app.subprocess.Popen',side_effect=create):a.worker(Path(td)/'mock.exe',None)
            self.assertEqual(oldfile.read_bytes(),b'prior evidence')
        messages=[]
        while not a.messages.empty():messages.append(a.messages.get_nowait())
        self.assertEqual(messages[-1][0],'rx_end');self.assertEqual(sum(k=='rx_end' for k,v in messages),1);self.assertIsNone(a.rx_process);return messages
    def test_start_displays_pending_not_running_until_data(self):
        a=self.app();self.start(a);self.assertEqual(a.rx_session['state'],'starting');self.assertIn('keine IQ-Daten',a.status.get());self.assertEqual(a.counter.row(2),(0,0,0))
    def test_no_device_failed_not_ready(self):
        a=self.app();m=self.worker(a);self.assertEqual(m[-1][1][0],'failed');self.assertNotIn('rx_started',[k for k,v in m]);self.assertIn('IQ-Daten',m[-1][1][1])
    def test_immediate_stop_before_any_data_failed(self):
        a=self.app();m=self.worker(a,stop='before');self.assertEqual(m[-1][1][0],'failed');self.assertNotIn('rx_started',[k for k,v in m]);self.assertIn('IQ-Daten',m[-1][1][1])
    def test_stop_races_not_found_exit_still_failed(self):
        a=self.app();m=self.worker(a,stop='on_eof');self.assertEqual(m[-1][1][0],'failed');self.assertIn('IQ-Daten',m[-1][1][1])
    def test_short_incomplete_iq_block_does_not_start(self):
        a=self.app();m=self.worker(a,raw=b'\0'*19,returncode=0,stop='on_eof');self.assertEqual(m[-1][1][0],'failed');self.assertNotIn('rx_started',[k for k,v in m]);self.assertIn('IQ-Daten',m[-1][1][1])
    def test_open_error_with_stop_preserves_failure(self):
        a=self.app();m=self.worker(a,stop='before',raise_on_open=OSError('synthetic open failure'));self.assertEqual(m[-1][1][0],'failed');self.assertIn('synthetic open failure',m[-1][1][1]);self.assertNotIn('rx_started',[k for k,v in m])
    def test_normal_live_stop_after_complete_block(self):
        a=self.app();m=self.worker(a,raw=b'\0'*40,returncode=0,stop='on_eof');self.assertEqual(m[-1][1][0],'stopped');self.assertEqual([k for k,v in m].count('rx_started'),1)
    def test_unexpected_exit_after_iq_remains_failed(self):
        a=self.app();m=self.worker(a,raw=b'\0'*40,returncode=5);self.assertEqual(m[-1][1][0],'failed');self.assertEqual([k for k,v in m].count('rx_started'),1)
    def test_poll_promotes_once_on_actual_samples_and_finishes(self):
        a=self.app();self.start(a);a.messages.put(('rx_started',20));a.poll();self.assertEqual(a.rx_session['state'],'running');self.assertIn('Empfang läuft',a.status.get());a.messages.put(('rx_end',('failed','Fehler')));a.poll();self.assertEqual(a.rx_session['state'],'failed');self.assertEqual(a.status.get(),'Fehler')
    def test_late_started_message_cannot_undo_stop_status(self):
        a=self.app();self.start(a);a.rx_stop.set();a.messages.put(('rx_started',20));a.poll();self.assertNotIn('Empfang läuft',a.status.get());a.messages.put(('rx_end',('failed','Fehler')));a.poll();self.assertEqual(a.rx_session['state'],'failed')
if __name__=='__main__':unittest.main()
