from pathlib import Path
import tempfile,unittest,shutil,json
from unittest.mock import patch,Mock
import rf
from evidence import evidence
from app import App
from signal_history import SignalHistory
class Table:
    def __init__(self):self.rows={}
    def get_children(self):return list(self.rows)
    def exists(self,key):return key in self.rows
    def insert(self,*args,iid):self.rows[iid]={}
    def item(self,key,**kwargs):self.rows[key]=kwargs
    def delete(self,key):del self.rows[key]
    def see(self,key):pass
class ReplayCompletion(unittest.TestCase):
    def counter(self):
        c=rf.Counters();c.add([(1+i*.001,10,1,i) for i in range(4)]+[(1+i*.001,19,1,i) for i in (0,1)])
        return c
    def evaluate(self,mode,state):
        with tempfile.TemporaryDirectory() as td:
            return evidence(Path(td),10,'B0.10',{'mode':mode,'state':state},{10:1,19:1},self.counter())
    def test_worker_stops_before_file_end_and_prefix_cannot_prove(self):
        import queue,threading
        a=self.stub('replay','running');a.rx_stop=threading.Event();a.messages=queue.Queue();a.rx_process=None
        stream=Mock()
        frames=[(1+i*.001,10,1,i) for i in range(4)]
        def prefix(raw):
            self.assertEqual(len(raw),400000);a.rx_stop.set()
            return frames,[10]
        stream.push.side_effect=prefix;stream.flush.return_value=([],None);stream.display_bounds=(0,2)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'synthetic.iq';p.write_bytes(b'0'*400002)
            with patch('app.rf.Stream',return_value=stream):a.worker(None,p)
            stream.push.assert_called_once()
            k,payload=a.messages.get_nowait();self.assertEqual(k,'rf')
            k,outcome=a.messages.get_nowait();self.assertEqual(k,'rx_end');self.assertEqual(outcome[0],'stopped')
            c=rf.Counters();c.add(payload[0])
            result=evidence(Path(td),10,'B0.10',{'mode':'replay','state':outcome[0]},{10:1},c)
            self.assertEqual(result['RF']['events'],1);self.assertEqual(result['RF']['frames'],4)
            self.assertEqual(result['RF']['status'],'OFFEN')

    def test_interrupted_replay_not_proven(self):
        result=self.evaluate('replay','stopped')
        self.assertEqual(result['RF']['status'],'OFFEN')
        self.assertEqual(result['RF']['events'],1);self.assertEqual(result['RF']['frames'],4)
        self.assertFalse(result['hardware_release'])
        self.assertFalse(result['slot_plan']['simultaneous_qualified'])
    def test_completed_replay_can_prove_counts(self):self.assertEqual(self.evaluate('replay','complete')['RF']['status'],'BELEGT')
    def test_normal_live_stop_can_prove_counts(self):self.assertEqual(self.evaluate('live','stopped')['RF']['status'],'BELEGT')
    def test_failed_never_proven(self):self.assertEqual(self.evaluate('replay','failed')['RF']['status'],'OFFEN')
    def test_running_never_proven(self):self.assertEqual(self.evaluate('replay','running')['RF']['status'],'OFFEN')
    def test_stopped_unknown_source_not_proven(self):self.assertEqual(self.evaluate(None,'stopped')['RF']['status'],'OFFEN')
    def stub(self,mode,state):
        a=App.__new__(App);a.table=Table();a.plan={10:1,19:1};a.counter=self.counter();a.rx_active=state=='running'
        a.rx_session={'mode':mode,'state':state,'source':'synthetic'}
        return a
    def test_table_interrupted_replay_not_green(self):
        a=self.stub('replay','stopped');a.refresh();self.assertNotEqual(a.table.rows['10']['tags'],('ok',))
    def test_table_failed_not_green(self):
        a=self.stub('replay','failed');a.refresh();self.assertNotEqual(a.table.rows['10']['tags'],('ok',))
    def test_table_running_not_green(self):
        a=self.stub('replay','running');a.refresh();self.assertNotEqual(a.table.rows['10']['tags'],('ok',))
    def test_table_completed_replay_is_green(self):
        a=self.stub('replay','complete');a.refresh();self.assertEqual(a.table.rows['10']['tags'],('ok',))
    def test_table_live_stop_is_green(self):
        a=self.stub('live','stopped');a.refresh();self.assertEqual(a.table.rows['10']['tags'],('ok',))
    def test_actual_save_interrupted_replay_stays_open(self):
        import pymupdf
        a=self.stub('replay','stopped');a.acc_id=Mock();a.acc_id.get.return_value=10;a.acc_rev=Mock();a.acc_rev.get.return_value='B0.10'
        a.evidence_widgets={k:(Mock(),Mock()) for k in ('U1','U4','RF')}
        a.history=SignalHistory();a.history.add(0,2,[10,20]);a.last_pdf=None;a.pdf_open=Mock()
        a.status=Mock();a.acc_status=Mock();a.acc_capture=Mock();a.acc_metrics=Mock()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);shutil.copyfile(Path(__file__).resolve().parents[1]/'Buzzer-Logo.png',root/'Buzzer-Logo.png')
            with patch('app.ROOT',root),patch('app.messagebox.showerror') as error:
                a.save_acceptance();error.assert_not_called()
            self.assertEqual(a.evidence_widgets['RF'][0].config.call_args.kwargs['text'],'OFFEN')
            paths=list((root/'protokolle').glob('Abnahme-ID10-*.json'));self.assertEqual(len(paths),1)
            r=json.loads(paths[0].read_text(encoding='utf8'));self.assertEqual(r['automatic_evidence']['RF']['status'],'OFFEN');self.assertFalse(r['automatic_release'])
            with pymupdf.open(paths[0].with_suffix('.pdf')) as pdf:
                text=' '.join(page.get_text() for page in pdf)
            self.assertIn('0/3 dokumentierte Nachweisbereiche',text)
            self.assertIn('Dateiauswertung abgebrochen',text)
if __name__=='__main__':unittest.main(verbosity=2)
