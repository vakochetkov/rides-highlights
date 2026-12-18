import unittest
from discoveries import passing_track
from specialists import distinct
from union_review import merge


class DiscoveryTests(unittest.TestCase):
    def test_overlapping_methods_keep_all_tags_and_times(self):
        rows=[dict(start=a,end=b,id=i,label=name) for i,(a,b,name) in enumerate([
            (5,17,'View'),(1,8,'Turn'),(17,21,'Turn'),(26,34,'Person')])]
        out=merge(rows)
        self.assertEqual([(r['start'],r['end']) for r in out],[(1,21),(26,34)])
        self.assertEqual(out[0]['labels'],['Turn','View'])
        self.assertEqual(out[0]['ids'],[1,0,2])

    def test_flank_track_must_move_grow_and_exit(self):
        frames=[[[2,.9,310+18*i,120,55+14*i,70+6*i]] for i in range(12)]
        self.assertGreater(passing_track(frames+[[]]*36)[0],0)
        self.assertEqual(passing_track([frames[-1]]*48)[0],0)
        self.assertEqual(passing_track(frames[::-1]+[[]]*36)[0],0)
        self.assertEqual(passing_track(frames[::3]+[[]]*44)[0],0)
        self.assertEqual(passing_track([[]]*36+frames)[0],0)

    def test_no_filler_when_not_enough_evidence(self):
        events=[dict(sec=t,score=q) for t,q in [(12602,8),(12615,3),(12625,5),(12720,1)]]
        self.assertEqual([r['sec'] for r in distinct(events)],[12625,12720])
        self.assertEqual(distinct([]),[])

if __name__=='__main__':unittest.main()
