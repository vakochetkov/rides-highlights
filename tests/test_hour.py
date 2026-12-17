import unittest
import numpy as np
from launches import find
from review_reels import equal_picks


class HourTests(unittest.TestCase):
    def setUp(self):
        self.telemetry=np.array([[float(t+30),1,v] for t,v in enumerate([18,18,21,27,38,50,61,72,84,95,101,104,104])])

    def test_one_pull_keeps_lead_in_and_tail(self):
        rows=find(self.telemetry)
        self.assertEqual(len(rows),1)
        r=rows[0]
        self.assertEqual((r['initial'],r['target']),(18,100))
        self.assertEqual(r['start'],r['low']-7)
        self.assertGreater(r['end'],41)

    def test_do_not_cross_gps_or_clock_gap(self):
        for col,delta in [(1,1),(0,8)]:
            samples=self.telemetry.copy();samples[6:,col]+=delta
            self.assertEqual(find(samples),[])

    def test_single_spike_not_enough(self):
        samples=self.telemetry.copy();samples[-4:,2]=[84,115,85,84]
        self.assertEqual(find(samples),[])

    def test_common_budget_applied_before_chronological_sort(self):
        rows=[dict(start=i,score=q) for i,q in enumerate([.1,.8,.3,.9])]
        self.assertEqual(equal_picks({'picks':rows},2),[rows[1],rows[3]])

if __name__=='__main__':unittest.main()
