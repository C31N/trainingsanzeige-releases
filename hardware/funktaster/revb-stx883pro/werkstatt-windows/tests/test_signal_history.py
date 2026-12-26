import unittest
from signal_history import SignalHistory
class SignalHistoryTest(unittest.TestCase):
 def test_window_peaks_and_clip(self):
  h=SignalHistory(2);h.add(0,1,[1,12,2,3]);h.add(1,2,[2,22,3,4]);self.assertEqual(h.bounds(),(0,2));self.assertEqual(h.window(1,0),(0,1));self.assertEqual(h.window(1,100),(1,2));self.assertEqual(h.peaks(0,2,2),[12,22]);h.add(2,3,[4,5]);self.assertEqual(h.bounds(),(1,3));h.clear();self.assertEqual(h.peaks(0,1,1),[None])
 def test_more_than_one_frame_per_pixel_does_not_hide_peak(self):
  h=SignalHistory();h.add(0,.5,[2,3,39,4]);self.assertEqual(h.peaks(0,.5,1),[39])
if __name__=='__main__':unittest.main()

