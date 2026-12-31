import unittest
from unittest.mock import patch
import numpy as np
from route_signals import route_geometry,pace,relief,search
from recovery_scan import shortlist
from recovery_review import choose


def block(degrees=0):
    t=np.arange(51,dtype=float);bearing=np.radians(t*degrees/50)
    x,y=(np.cumsum(16*v)/111195 for v in (np.cos(bearing),np.sin(bearing)))
    return np.array([t,t,x,y,np.full_like(t,16.)]).T


class Recovery(unittest.TestCase):
    def test_geometry(self):
        self.assertEqual(route_geometry(block()),[])
        self.assertIn('sweep',{x[0] for x in route_geometry(block(125))})

    def test_pace_needs_real_increase(self):
        b=block();self.assertEqual(pace(b),[])
        b[:,4]+=np.minimum(b[:,0],13)*1.1
        self.assertIn('roll',{x[0] for x in pace(b)})
        b=block();b[6,4]+=20;self.assertEqual(pace(b),[])

    def test_do_not_join_untracked_edges(self):
        self.assertEqual(search({'status':'no matching GPX'},70),[])
        b=block(150);b[15:,0]+=8
        with patch('route_signals.elevations',return_value={}),patch('route_signals.blocks',return_value=[b]):
            self.assertEqual(search(dict(status='estimated',track='test'),65),[])

    def test_bad_elevation_not_a_viewpoint(self):
        b=block();alt={i:100. for i in range(51)};alt[27]=39000.
        self.assertEqual(relief(b,alt),[])
        self.assertTrue(relief(b,{i:100+i*.9 for i in range(51)}))

    def test_no_overlap_and_no_camera_pause(self):
        raw=[dict(method='curve',a=t,b=t+15,score=2.) for t in [12,43,94]]
        prior=[dict(a=24,b=38)]
        kept=shortlist(raw,[(0,50),(60,130)],prior)
        self.assertEqual([r['a'] for r in kept],[94])
        with self.assertRaises(ValueError):choose('20260617',[],[(10,26,'fuel','title','note')],prior)
