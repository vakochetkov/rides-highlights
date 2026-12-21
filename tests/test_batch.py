import unittest
from unittest.mock import patch
from pathlib import Path
import numpy as np
from ride_batch import selection
from batch_gps import assess


class BatchTests(unittest.TestCase):
    def setUp(self):
        pts=np.arange(0,400,4.)
        self.idx=dict(pts=pts,wall=pts+36000+600*(pts>=200),confidence=np.ones(len(pts)),vectors=np.eye(len(pts)))
        self.meta={'duration':400.}

    def test_sort_and_exclude_camera_break_and_overlap(self):
        with patch('ride_batch.visual_candidates',return_value=[(6,'View',200,50,14),(4,'Road',320,80,14),
                                                              (3,'Road',324,81,14),(2,'Nature',80,20,14)]):
            rows=selection(Path('.'),self.meta,self.idx,{},6)
        self.assertEqual([r['start'] for r in rows],[0,73,313,390])
        self.assertTrue(all(a['end']<=b['start'] for a,b in zip(rows,rows[1:])))

    def test_no_gps_is_normal(self):
        self.assertEqual(assess(None,None,None,None),{'status':'video only'})
        with patch('ride_batch.visual_candidates',return_value=[]):
            rows=selection(Path('.'),self.meta,self.idx,{'status':'unmatched'},12)
        self.assertEqual([r['label'] for r in rows],['Opening','Closing'])

    def test_estimated_acceleration_gets_its_own_range(self):
        with patch('ride_batch.visual_candidates',return_value=[]),patch('ride_batch.np.load',return_value=[]),\
                patch('ride_batch.pulls',return_value=[dict(low=50,high=63,score=60)]):
            rows=selection(Path('.'),self.meta,self.idx,{'status':'estimated'},5)
        self.assertEqual(rows[1],dict(start=45,end=68,label='Acceleration?'))

if __name__=='__main__':unittest.main()
