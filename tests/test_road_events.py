import unittest
try:
    import numpy as np
    import cv2
except ImportError:
    raise unittest.SkipTest('Use .vision for the road-event tests')
from road_events import features, motion, peaks, transitions


class EventTests(unittest.TestCase):
    def test_stationary_then_rolling(self):
        flow=np.r_[np.zeros(54),np.full(54,.012)]
        self.assertTrue(any(abs(offset)<.5 and idle<.002 and b>.01 for offset,a,b,idle in transitions(flow)))
        self.assertFalse(transitions(np.full(108,np.nan)))

    def test_pan_is_not_expansion(self):
        im=np.random.default_rng(21).integers(0,256,(96,320),dtype=np.uint8)
        pan=cv2.warpAffine(im,np.float32([[1,0,4],[0,1,0]]),(320,96))
        self.assertLess(abs(motion(im,pan)),.0025)

    def test_signal_separate_from_crowding(self):
        signal=[9,.62,44,50,20,45]
        self.assertEqual(features([signal]),(.62,0,0))
        light,jam,count=features([signal,[2,.8,10,100,145,128],[5,.91,450,72,170,200],[2,.81,300,125,88,70]])
        self.assertEqual(count,3);self.assertGreater(jam,1.4)

    def test_no_repeating_old_picks(self):
        t=np.arange(0,200,4);score=np.ones_like(t);score[12]=30;score[13]=15
        good=peaks(t,score,3,24,[48]);self.assertTrue(all(abs(t[i]-48)>=24 for i in good))
