from pathlib import Path
import tempfile,unittest
from evidence import evidence
from rf import Counters
class RFCompleteness(unittest.TestCase):
 def evaluate(self,events,plan=1,state='complete'):
  c=Counters();c.add(events)
  with tempfile.TemporaryDirectory() as td:return evidence(Path(td),2,'B0.10',{'state':state},{2:plan},c)
 def test_partial_is_not_fully_proven(self):
  for n in (1,2,3):
   with self.subTest(n=n):
    r=self.evaluate([(1+i*.001,2,1,i) for i in range(n)])
    self.assertEqual(r['RF']['status'],'ABWEICHUNG');self.assertEqual(r['RF']['events'],1);self.assertEqual(r['RF']['frames'],n);self.assertEqual(r['RF']['complete_events'],0);self.assertFalse(r['hardware_release'])
 def test_complete_repeats_are_proven(self):
  r=self.evaluate([(1+i*.001,2,1,i) for i in range(4)]);self.assertEqual(r['RF']['status'],'BELEGT');self.assertEqual(r['RF']['complete_events'],1);self.assertFalse(r['hardware_release'])
 def test_duplicates_do_not_count_as_repeats(self):
  r=self.evaluate([(1+i*.001,2,1,0) for i in range(4)]);self.assertEqual(r['RF']['frames'],1);self.assertEqual(r['RF']['status'],'ABWEICHUNG')
 def test_running_never_proven(self):
  r=self.evaluate([(1+i*.001,2,1,i) for i in range(4)],state='running');self.assertEqual(r['RF']['status'],'OFFEN')
class Table:
 def __init__(self):self.rows={}
 def get_children(self):return list(self.rows)
 def exists(self,key):return key in self.rows
 def insert(self,*args,iid):self.rows[iid]={}
 def item(self,key,**kwargs):self.rows[key]=kwargs
 def delete(self,key):del self.rows[key]
 def see(self,key):pass
class TableCompleteness(unittest.TestCase):
 def test_partial_marker_not_green(self):
  from app import App
  a=App.__new__(App);a.table=Table();a.plan={2:1};a.rx_active=False;a.counter=Counters();a.counter.add([(1,2,1,0)]);a.refresh()
  self.assertEqual(a.table.rows['2']['tags'],('warn',));self.assertIn('Telegramme fehlen',a.table.rows['2']['values'][-1])
  a.counter.add([(1.001,2,1,1),(1.002,2,1,2),(1.003,2,1,3)]);a.refresh();self.assertEqual(a.table.rows['2']['tags'],('ok',))
if __name__=='__main__':unittest.main(verbosity=2)