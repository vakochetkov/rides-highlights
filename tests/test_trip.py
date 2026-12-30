import unittest
import numpy as np
from trip_source import blocks
from trip_sync import consensus
from trip_rank import group,constrain,select,gps_events,METHODS


class TripTests(unittest.TestCase):
    def test_timebase_and_guards(self):
        for length in (14297.933333,7489.956,14247.633333):
            tiles=list(blocks(length))
            self.assertEqual(tiles[0]['start'],0)
            self.assertEqual(tiles[-1]['end'],length)
            for a,b in zip(tiles,tiles[1:]):
                self.assertEqual(a['hi'],b['lo'])
                self.assertEqual(a['end']-b['start'],90)

    def test_clock_uses_independent_groups(self):
        lags=np.arange(-90,91);x=np.zeros((12,len(lags)));x[:,85]=1
        self.assertEqual(consensus(x,lags)['delay'],-5)
        self.assertEqual(consensus(x,lags)['status'],'estimated')
        x[1::2,110]=2
        self.assertEqual(consensus(x,lags)['status'],'unmatched')
        self.assertNotEqual(consensus(x[:6],lags)['status'],'estimated')
        self.assertNotEqual(consensus(x*0,lags)['status'],'estimated')

    def test_no_gps_no_fallback_to_july(self):
        events,paired=gps_events(None,None,dict(status='unmatched'))
        self.assertEqual(events,[]);self.assertEqual(paired.shape,(0,3))

    def test_cut_cannot_cross_pause(self):
        parts=[(0,40),(44,100)]
        self.assertIsNone(constrain(('turn',42,.7,'test'),parts))
        self.assertEqual(constrain(('turn',37,.7,'test'),parts)['b'],40)
        self.assertEqual(constrain(('turn',47,.7,'test'),parts)['a'],44)

    def test_chain_cannot_swallow_road(self):
        rows=[dict(t=i,left=0,method='curve') for i in [20,31,42]]
        self.assertEqual(list(map(len,group(rows))),[2,1])
        self.assertEqual(METHODS['ride'][1],METHODS['dml'][1])
        self.assertNotEqual(METHODS['ride'][1],METHODS['turn'][1])

    def test_overlap_and_diversity(self):
        rows=[dict(a=t-10,b=t+10,t=t,title='Road',score=s,vector=np.array(v)) for t,s,v in
              [(20,5,[1,0]),(30,4.9,[0,1]),(80,4.8,[1,0]),(120,4.7,[0,1])]]
        self.assertEqual(select(rows,2,5),[0,3])

if __name__=='__main__':unittest.main()
