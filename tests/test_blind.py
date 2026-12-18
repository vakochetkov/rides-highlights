import unittest
from blind_source import DURATION, verify_spans
from blind_trial import anchor,frame_start,CUT


class BlindTests(unittest.TestCase):
    def test_never_use_a_window_crossing_a_pause(self):
        verify_spans([30],[(0,120)])
        with self.assertRaises(ValueError):verify_spans([30],[(0,65),(69,300)])

    def test_pick_strongest_inside_one_road(self):
        self.assertEqual(anchor([dict(sec=305,score=1),dict(sec=360,score=2)],300),54)
        self.assertIsNone(anchor([],300))
        self.assertIsNone(frame_start(None))
        with self.assertRaises(ValueError):anchor([dict(sec=391,score=5)],300)

    def test_edges_and_frame_alignment(self):
        self.assertEqual(frame_start(anchor([dict(sec=301,score=1)],300)),0)
        self.assertEqual(frame_start(anchor([dict(sec=389,score=1)],300)),(DURATION-CUT)*30)
        self.assertEqual(frame_start(12.125),364)
        with self.assertRaises(ValueError):frame_start(79)

if __name__=='__main__':unittest.main()
