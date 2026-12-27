from pathlib import Path
import unittest,tempfile,tkinter as tk
from tkinter import ttk
from unittest.mock import patch,MagicMock
from app import App
from evidence import slot_plan,slot_summary,evidence
from acceptance_report import make_report
from signal_history import SignalHistory
import rf
class Var:
 def __init__(self,v):self.v=v
 def get(self):return self.v
 def set(self,v):self.v=v
class PlanTests(unittest.TestCase):
 def stub(self):
  a=App.__new__(App);a.rx_active=False;a.expected=Var('3');a.ids={i:Var(False) for i in range(1,10)};a.extra_ids=set();a.plan={2:3};a.counter=rf.Counters();a.counter.add([(1,2,1,0)]);a.history=SignalHistory();a.history.add(0,1,[1]);a.rx_session={'state':'complete'};a.redraw_signal=MagicMock();a.refresh=MagicMock();a.status=Var('old');a.plan_note=Var('old');return a
 def test_empty_selection_preserves_all_existing_evidence(self):
  a=self.stub()
  with patch('app.messagebox.showwarning') as warn:a.new_plan();warn.assert_called_once()
  self.assertEqual(a.plan,{2:3});self.assertEqual(a.counter.row(2)[0],1);self.assertEqual(a.rx_session,{'state':'complete'});self.assertEqual(a.history.bounds(),(0.,1.))
 def test_valid_plan_accepts_many_extended_ids_atomically(self):
  a=self.stub();a.ids[1].set(True);a.extra_ids={10,18,19,255};a.new_plan();self.assertEqual(a.plan,{1:3,10:3,18:3,19:3,255:3});self.assertEqual(a.counter.row(2),(0,0,0));self.assertEqual(a.history.bounds(),(0.,0.));self.assertIsNone(a.rx_session);self.assertIn('Kollisionen',a.plan_note.get())
 def test_invalid_extra_id_never_replaces_plan(self):
  a=self.stub();a.extra_ids={10,256};
  with patch('app.messagebox.showerror') as err:a.new_plan();err.assert_called_once()
  self.assertEqual(a.plan,{2:3});self.assertEqual(a.counter.row(2)[0],1)
 def test_invalid_count_never_replaces_plan(self):
  a=self.stub();a.expected.set('0');a.extra_ids={10,19};
  with patch('app.messagebox.showerror') as err:a.new_plan();err.assert_called_once()
  self.assertEqual(a.plan,{2:3})
 def test_nine_unique_slots_do_not_claim_simultaneous_validation(self):
  s=slot_plan(range(1,10));self.assertEqual(s['unique_slots'],9);self.assertEqual(s['shared_slots'],{});self.assertFalse(s['simultaneous_qualified']);self.assertIn('keine Zusicherung',slot_summary(range(1,10)))
 def test_all_255_ids_preserved_and_shared_slots_explicit(self):
  s=slot_plan(range(1,256));self.assertEqual(s['ids'],list(range(1,256)));self.assertEqual(s['unique_slots'],9);self.assertEqual(len(s['shared_slots']),9);self.assertIn(255,s['slots']['3']);self.assertFalse(s['simultaneous_qualified'])
 def test_acceptance_report_slot_warning_and_no_release(self):
  import pymupdf
  c=rf.Counters();c.add([(1,1,1,0),(2,10,1,0),(3,19,1,0)]);h=SignalHistory();h.add(0,4,[10,20]);plan={1:1,10:1,19:1};
  with tempfile.TemporaryDirectory() as td:
   ev=evidence(Path(td),10,'B0.10',{'state':'complete'},plan,c);self.assertEqual(ev['slot_plan']['shared_slots'],{'1':[1,10,19]});self.assertFalse(ev['hardware_release']);r={'id':10,'revision':'B0.10','created':'2026-12-27T07:00:00','automatic_evidence':ev,'live_capture':{'mode':'replay','source':'synthetic','state':'complete'},'live_rx':c.summary()};f=Path(td)/'test.pdf';make_report(f,r,h,c.frames,Path(__file__).resolve().parents[1]/'Buzzer-Logo.png');d=pymupdf.open(f);text='\n'.join(page.get_text() for page in d);d.close();self.assertIn('mehrfach belegte Slots',text);self.assertIn('Kollisionen möglich',text);self.assertIn('Keine automatische Betriebs-',text)
class GuiTest(unittest.TestCase):
 def test_multi_select_and_cancel_in_real_tk(self):
  with patch('serial.tools.list_ports.comports',return_value=[]):
   root=tk.Tk();root.withdraw();a=App(root);root.update()
   try:
    a.choose_extra_ids();root.update();dlg=next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel));
    def walk(w):
     for child in w.winfo_children():yield child;yield from walk(child)
    box=next(w for w in walk(dlg) if isinstance(w,tk.Listbox));self.assertEqual(box.size(),246);box.selection_set(0);box.selection_set(8);box.selection_set(245)
    next(w for w in walk(dlg) if isinstance(w,ttk.Button) and w.cget('text')=='Übernehmen').invoke();root.update();self.assertEqual(a.extra_ids,{10,18,255});self.assertEqual(a.extra_label.get(),'Weitere IDs (3)')
    a.choose_extra_ids();root.update();dlg=next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel));box=next(w for w in walk(dlg) if isinstance(w,tk.Listbox));self.assertEqual(box.curselection(),(0,8,245));box.selection_clear(0,'end');next(w for w in walk(dlg) if isinstance(w,ttk.Button) and w.cget('text')=='Abbrechen').invoke();self.assertEqual(a.extra_ids,{10,18,255})
   finally:a.close()
if __name__=='__main__':unittest.main(verbosity=2)
