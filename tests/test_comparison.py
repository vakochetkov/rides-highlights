import unittest
from collections import Counter
import numpy as np
from align_clock import spans
from compare import select
from gpx_pair import reliable
from library import union


class CumulativeTests(unittest.TestCase):
    def test_nested_and_touching_ranges_keep_every_label(self):
        r=[{'start':a,'end':b,'query':q,'pass':i} for i,(a,b,q) in enumerate([(6,12,'Views'),(1,14,'Bends'),(14,19,'Church?'),(20,21,'Views')])]
        u=union(r)
        self.assertEqual([(g['start'],g['end']) for g in u],[(1,19),(20,21)])
        self.assertEqual(u[0]['labels'],['Bends','Views','Church?'])
        self.assertEqual(sum(len(g['originals']) for g in u),4)

    def test_same_budget_and_no_fabricated_hit(self):
        rows=select([(0,8,'a'),(179,9,'b'),(31,8,'c'),(29,8,'d')])
        self.assertEqual([(x['start'],x['end']) for x in rows],[(23,35),(168,180)])
        self.assertEqual(rows[0]['label'],'d')
        self.assertEqual(select([]),[])

    def test_clock_rejects_uncertain_digits_and_recording_breaks(self):
        pts=np.arange(11)*4.
        wall=pts+54000;wall[7:]+=300
        quality=np.ones(11);quality[3]=0
        self.assertEqual(list(spans(pts,wall,quality)),[(0,8,54000,54008),(16,24,54016,54024),(28,40,54328,54340)])

    def test_drop_delayed_and_catch_up_edges(self):
        points=[(k,50+k*.0001,10) for k in [*range(8),*range(14,31)]]
        points[15]=(21,50.0024,10)
        counts=Counter();runs=reliable([points],counts)
        self.assertEqual(counts['late_edges'],1)
        self.assertGreater(counts['velocity_discontinuities'],0)
        self.assertTrue(all(b[0]-a[0]<=3 for r in runs for a,b in zip(r,r[1:])))
        self.assertFalse(any(t==21 for r in runs for t,*_ in r))

if __name__=='__main__':unittest.main()
