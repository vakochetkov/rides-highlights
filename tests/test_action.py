import unittest
import numpy as np
from action_review import absorb
from action_tracks import outward
from mark_audit import coverage,validate
from sound_scan import measure,N,SR
from sound_review import bursts


class Revision(unittest.TestCase):
    def test_revision_preserves_turn_before_pull(self):
        old=dict(a=20,b=41,t=30,method='pull',tier=0,note='n',subject='Action',title='Acceleration')
        with self.assertRaises(ValueError):absorb([old],dict(a=0,b=26,title='Bend',choices=[]))
        revised=absorb([old],dict(a=0,b=50,title='Bend and acceleration',choices=[]))
        self.assertEqual(revised[0]['choices'][0]['a'],20)

    def test_audit_point_and_range(self):
        rows=[dict(a=5,b=12),dict(a=9,b=15)]
        self.assertEqual(coverage(dict(a=3,b=None),rows)['nearest_s'],2)
        self.assertTrue(coverage(dict(a=5,b=None),rows)['hit'])
        self.assertFalse(coverage(dict(a=15,b=None),rows)['hit'])
        self.assertEqual(coverage(dict(a=4,b=20),rows)['covered_s'],10)
        with self.assertRaises(ValueError):validate(dict(version='old'),dict(origin=0,length=8,key='new'))

    def test_track_not_a_static_neighbor(self):
        track=[(i,2,300+34*i,160,35+15*i,60) for i in range(9)]
        self.assertEqual(outward(track)['side'],'right')
        self.assertIsNone(outward([(i,2,540,160,164,60) for i in range(10)]))

    def test_sound_excludes_hum_and_keeps_brief_changes(self):
        t=np.arange(N)/SR
        frames=np.tile(.01+.001*np.sin(2*np.pi*62.5*t),(36,1))
        for i in [1,4,32]:frames[i]+=.005*(np.sin(2*np.pi*450*t)+np.sin(2*np.pi*960*t))
        x,_=measure(frames);events=bursts(x)
        self.assertEqual([r['active'] for r in events],[.5,.25])
        self.assertEqual(events[0]['a'],.25)
