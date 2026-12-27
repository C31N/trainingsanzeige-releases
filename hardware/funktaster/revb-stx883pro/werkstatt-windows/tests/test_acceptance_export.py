import json
from datetime import datetime
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch, Mock

import pymupdf
from reportlab.platypus import SimpleDocTemplate
import app
from app import App
from acceptance_report import make_report
from signal_history import SignalHistory

ROOT = Path(__file__).resolve().parents[1]
RESULT = {'created':'2026-12-28T01:00:00','id':12,'revision':'B0.11',
          'automatic_evidence':{},'live_capture':None,'live_rx':{},
          'automatic_release':False}


class Var:
    def __init__(self, value=None):
        self.value = value
    def get(self):
        return self.value
    def set(self, value):
        self.value = value


def partial_pdf(doc, *args, **kwargs):
    # Simulate the real PDF writer failing after partial bytes hit disk.
    Path(doc.filename).write_bytes(b'%PDF-1.4\npartial synthetic')
    raise OSError('synthetic PDF disk write failure')


def fake_app():
    a = App.__new__(App)
    a.refresh_acceptance = Mock()
    a.acc_id = Var(12)
    a.acc_rev = Var('B0.11')
    a.current_evidence = {}
    a.rx_session = None
    a.counter = Mock()
    a.counter.summary.return_value = {}
    a.counter.frames = []
    a.history = SignalHistory()
    a.last_pdf = None
    a.pdf_open = Mock()
    a.status = Var('old status')
    return a


class AcceptanceExportTests(unittest.TestCase):
    def make(self, output):
        return make_report(output, RESULT, SignalHistory(), [], ROOT/'Buzzer-Logo.png')

    def test_partial_pdf_failure_leaves_no_final_or_temp_file(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'report.pdf'
            with patch.object(SimpleDocTemplate,'build',partial_pdf),self.assertRaises(OSError):
                self.make(out)
            self.assertEqual(list(Path(td).iterdir()), [])

    def test_existing_pdf_is_never_replaced_on_failure(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'report.pdf'
            out.write_bytes(b'prior verified synthetic report')
            before=out.read_bytes()
            with patch.object(SimpleDocTemplate,'build',partial_pdf),self.assertRaises(OSError):
                self.make(out)
            self.assertEqual(out.read_bytes(), before)
            self.assertEqual(list(Path(td).iterdir()), [out])

    def test_existing_pdf_is_never_replaced_on_success(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'report.pdf';out.write_bytes(b'prior verified synthetic report')
            before=out.read_bytes()
            with self.assertRaises(FileExistsError):self.make(out)
            self.assertEqual(out.read_bytes(), before)

    def test_concurrent_destination_is_not_replaced_at_publication(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'report.pdf'
            def race(doc,*args,**kwargs):
                Path(doc.filename).write_bytes(b'completed staged synthetic report')
                out.write_bytes(b'concurrent prior report')
            with patch.object(SimpleDocTemplate,'build',race),self.assertRaises(FileExistsError):
                self.make(out)
            self.assertEqual(out.read_bytes(),b'concurrent prior report')
            self.assertEqual(list(Path(td).iterdir()),[out])

    def test_gui_duplicate_timestamp_preserves_previously_saved_pair(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);a=fake_app();shutil.copyfile(ROOT/'Buzzer-Logo.png',root/'Buzzer-Logo.png')
            clock=Mock();clock.datetime.now.return_value=datetime(2026,12,28,1,2,3,456)
            with patch('app.ROOT',root),patch('app.datetime',clock),patch('app.messagebox.showerror') as error:
                a.save_acceptance()
                before={f.name:f.read_bytes() for f in (root/'protokolle').iterdir()}
                self.assertEqual(len(before),2)
                previous_pdf=a.last_pdf
                a.current_evidence={'U1':{'status':'OFFEN','detail':'different synthetic content'}}
                a.save_acceptance()
            error.assert_called_once()
            self.assertEqual({f.name:f.read_bytes() for f in (root/'protokolle').iterdir()},before)
            self.assertEqual(a.last_pdf,previous_pdf)
            self.assertIn('nicht gespeichert',a.status.get())

    def test_gui_json_directory_failure_visible_and_no_pdf_attempt(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'protokolle').write_text('synthetic blocked directory')
            a=fake_app()
            with patch('app.ROOT',root),patch('app.messagebox.showerror') as error,patch('app.make_report') as pdf:
                a.save_acceptance()
            error.assert_called_once();pdf.assert_not_called()
            self.assertIn('nicht gespeichert',a.status.get())
            a.pdf_open.config.assert_not_called()

    def test_gui_partial_json_does_not_leave_final_or_temp(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);a=fake_app()
            def partial_json(path,*args,**kwargs):
                path.write_bytes(b'{"partial":')
                raise OSError('synthetic JSON disk write failure')
            with patch('app.ROOT',root),patch('app.messagebox.showerror') as error,patch('app.make_report') as pdf,patch.object(Path,'write_text',partial_json):
                a.save_acceptance()
            error.assert_called_once();pdf.assert_not_called()
            self.assertEqual(list((root/'protokolle').iterdir()), [])
            self.assertIn('nicht gespeichert',a.status.get())

    def test_gui_partial_pdf_reports_json_only_and_no_partial_pdf(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);a=fake_app();shutil.copyfile(ROOT/'Buzzer-Logo.png',root/'Buzzer-Logo.png')
            with patch('app.ROOT',root),patch('app.messagebox.showerror') as error,patch.object(SimpleDocTemplate,'build',partial_pdf):
                a.save_acceptance()
            error.assert_called_once()
            names=list((root/'protokolle').iterdir())
            self.assertEqual(len(names),1)
            self.assertEqual(names[0].suffix,'.json')
            self.assertFalse(json.loads(names[0].read_text(encoding='utf8'))['automatic_release'])
            self.assertIn('JSON gespeichert',a.status.get())
            self.assertIsNone(a.last_pdf)
            a.pdf_open.config.assert_not_called()

    def test_real_gui_handler_exports_readable_matched_pdf_json_pair(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);a=fake_app();shutil.copyfile(ROOT/'Buzzer-Logo.png',root/'Buzzer-Logo.png')
            with patch('app.ROOT',root),patch('app.messagebox.showerror') as error:
                a.save_acceptance()
            error.assert_not_called()
            files=list((root/'protokolle').iterdir())
            self.assertEqual(len(files),2)
            self.assertIsNotNone(a.last_pdf)
            self.assertEqual({f.stem for f in files},{a.last_pdf.stem})
            self.assertEqual(json.loads(a.last_pdf.with_suffix('.json').read_text(encoding='utf8'))['id'],12)
            with pymupdf.open(a.last_pdf) as pdf:
                text=' '.join(page.get_text() for page in pdf)
                self.assertIn('Buzzer-ID 12',text)
                self.assertIn('Keine automatische Betriebs-',text)
            a.pdf_open.config.assert_called_once_with(state='normal')
            self.assertIn('PDF und JSON gespeichert',a.status.get())


if __name__=='__main__':
    unittest.main()
