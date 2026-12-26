import unittest
from pathlib import Path
from app import App
from acceptance_report import chart_groups,make_report
from signal_history import SignalHistory,lane_groups,lane_page
import rf
from reportlab.graphics.shapes import Circle,PolyLine
class Var:
 def __init__(self,v=''):self.v=v
 def get(self):return self.v
 def set(self,v):self.v=v
class Control:
 def __init__(self):self.state=None
 def configure(self,**kw):self.state=kw.get('state')
class Canvas:
 def __init__(self):self.lines=[];self.labels=[]
 def winfo_width(self):return 400
 def winfo_height(self):return 400
 def delete(self,*a):self.lines.clear();self.labels.clear()
 def create_line(self,*a,**kw):self.lines.append((a,kw))
 def create_text(self,*a,**kw):self.labels.append(kw.get('text',''))
 def create_polygon(self,*a,**kw):pass
 def create_rectangle(self,*a,**kw):pass
 def create_oval(self,*a,**kw):pass
class GapHistory(SignalHistory):
 def peaks(self,a,b,width):return [12,None,24]+[None]*(width-3)
def fixture():
 a=App.__new__(App);a.wave=Canvas();a.signal_detail=Var();a.history=GapHistory();a.history.add(0,3,[4,5]);a.signal_window=lambda:(0,3);a.counter=rf.Counters();a.counter.add([(1,i,1,0) for i in range(1,11)]);a.plan={i:1 for i in range(1,11)};a.lane_page=0;a.lane_page_label=Var();a.lane_prev=Control();a.lane_next=Control();return a
class LaneTests(unittest.TestCase):
 def test_groups_preserve_all_255_ids(self):
  groups=lane_groups(range(255,0,-1));self.assertEqual([i for g in groups for i in g],list(range(1,256)));self.assertTrue(all(1<=len(g)<=9 for g in groups));self.assertEqual(lane_page(range(1,11),99),([10],1,2));self.assertEqual(lane_page([],4),([],0,1))
 def test_actual_gui_has_no_power_line_across_gap(self):
  a=fixture();a.redraw_signal();cross=[v for v,k in a.wave.lines if k.get('fill')=='#0866a9' and len(v)==4 and abs(v[2]-v[0])>1];self.assertEqual(cross,[])
 def test_actual_gui_pages_show_all_ten_ids_and_button_state(self):
  a=fixture();a.redraw_signal();self.assertEqual(a.lane_page_label.get(),'Spuren 1/2');self.assertEqual(a.lane_prev.state,'disabled');self.assertEqual(a.lane_next.state,'normal');self.assertIn('ID 9 | 1 D / 1 T',a.wave.labels);a.change_lane_page(1);self.assertEqual(a.lane_page_label.get(),'Spuren 2/2');self.assertIn('ID 10 | 1 D / 1 T',a.wave.labels);self.assertEqual(a.lane_next.state,'disabled');a.change_lane_page(1);self.assertEqual(a.lane_page,1);a.change_lane_page(-1);self.assertEqual(a.lane_page,0)
 def test_actual_gui_empty_history_disables_page_controls(self):
  a=fixture();a.signal_window=lambda:(0,0);a.lane_page=1;a.redraw_signal();self.assertEqual(a.lane_page_label.get(),'Spuren 1/1');self.assertEqual(a.lane_next.state,'disabled');self.assertEqual(a.lane_prev.state,'disabled')
 def test_pdf_groups_preserve_all_ids_and_isolated_signal_points(self):
  a=fixture();groups=chart_groups(a.history,a.counter.frames);self.assertEqual([i for ids,d in groups for i in ids],list(range(1,11)));self.assertIn('ID 10',[getattr(x,'text','') for x in groups[1][1].contents]);self.assertEqual(sum(isinstance(x,Circle) for x in groups[0][1].contents),2);self.assertEqual(sum(isinstance(x,PolyLine) for x in groups[0][1].contents),0)
 def test_real_pdf_text_has_both_groups(self):
  import pymupdf,tempfile
  a=fixture();r={'id':10,'revision':'TESTONLY','created':'2026-12-26T21:40:00','automatic_evidence':{},'live_capture':{'mode':'replay','source':'synthetic fixture','state':'complete'},'live_rx':a.counter.summary()}
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'report.pdf';make_report(p,r,a.history,a.counter.frames,Path(__file__).resolve().parents[1]/'Buzzer-Logo.png' if Path(__file__).resolve().parent.name=='tests' else Path(__file__).parent/'Buzzer-Logo.png');d=pymupdf.open(p);text='\n'.join(page.get_text() for page in d);self.assertIn('Sender-Spuren 1/2',text);self.assertIn('Sender-Spuren 2/2',text);self.assertIn('ID 10',text);self.assertIn('Keine automatische Betriebs-',text);d.close()
if __name__=='__main__':unittest.main(verbosity=2)
