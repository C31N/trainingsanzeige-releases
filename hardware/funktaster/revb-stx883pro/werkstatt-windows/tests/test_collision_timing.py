import unittest
from collision_timing import diagnose

def ref(i,start=1.):
 return [(start+event*2+dt,i,event,rep) for event in range(3) for rep,dt in enumerate((0,.084,.381,.732))]
def group(i,event,base,reps):return [(base+dt,i,event,r) for r,dt in enumerate((0,.084,.381,.732)) if r in reps]
class TimingTests(unittest.TestCase):
 def test_partial_overlap_and_valid_frames_separate(self):
  joint=group(2,10,5.,{0,1,2,3})+group(3,6,5.010,{2,3})
  d=diagnose([ref(2),ref(3)],joint);self.assertEqual(d['overlap_candidates'],2);self.assertEqual(len(d['missing_repeat_windows']),2);self.assertTrue(all(not r['crc_confirmed'] for r in d['missing_repeat_windows']));self.assertTrue(d['model_only']);self.assertEqual(d['observed'][1]['frames'],2)
 def test_no_overlap(self):
  d=diagnose([ref(2),ref(3)],group(2,9,10.,{0,1,2,3})+group(3,6,20.,{0,3}));self.assertEqual(d['overlap_candidates'],0);self.assertEqual(len(d['missing_repeat_windows']),2)
 def test_full_no_missing(self):
  self.assertEqual(diagnose([ref(2)],group(2,1,2.,range(4))+group(3,2,3.,range(4)))['missing_repeat_windows'],[])
 def test_unreferenced_partial_no_guess(self):
  d=diagnose([ref(2)],group(2,1,2.,range(4))+group(3,2,3.,{0}));self.assertEqual(len(d['unresolved']),1);self.assertEqual(d['missing_repeat_windows'],[])
 def test_group_not_in_order_unresolved(self):
  d=diagnose([ref(3)],group(2,1,2.,range(4))+[(3.8,3,7,0),(3.2,3,7,2)]);self.assertEqual(len(d['unresolved']),1)
 def test_mismatched_captured_offsets(self):
  d=diagnose([ref(3)],group(2,1,2.,range(4))+[(3.,3,7,0),(3.1,3,7,3)]);self.assertEqual(len(d['unresolved']),2)
 def test_three_complete_reference_required(self):
  with self.assertRaises(ValueError):diagnose([ref(3)[:8]],group(2,1,2.,range(4))+group(3,2,3.,{0}))
 def test_duplicate_reference_rejected(self):
  with self.assertRaises(ValueError):diagnose([ref(3),ref(3)],group(2,1,2.,range(4))+group(3,2,3.,{0}))
 def test_reject_bad_frames(self):
  for bad in ((float('nan'),3,3,0),(1,True,3,0),(1,3,3,4),(1,256,3,0)):
   with self.subTest(bad=bad):
    with self.assertRaises(ValueError):diagnose([ref(3)+[bad]],group(2,1,2.,range(4))+group(3,2,3.,{0}))
 def test_same_id_reference_only(self):
  with self.assertRaises(ValueError):diagnose([ref(2)+ref(3)],group(2,1,2.,range(4))+group(3,2,3.,{0}))
 def test_single_joint_disallowed(self):
  with self.assertRaises(ValueError):diagnose([ref(3)],group(3,2,3.,{0}))
if __name__=='__main__':unittest.main()
