import unittest
import pandas as pd
from metrics import summary, calibration, segments, timeline
from charts import threshold_chart, segment_chart, time_chart, calibration_chart
class MetricsTest(unittest.TestCase):
    def setUp(self):
        self.d=pd.DataFrame(dict(y=[1,1,0,0],score=[.8,.1,.4,.01],latency_s=[1,2,3,4],rule=['a']*4,date=pd.to_datetime(['2025-09-04']*4)))
    def test_matrix(self):
        m=summary(self.d,.18); self.assertEqual([m[k] for k in ('tp','fn','fp','tn')],[1,1,1,1]); self.assertEqual(m['miss'],.5)
    def test_threshold(self):
        self.assertEqual(summary(self.d,0)['fn'],0); self.assertEqual(summary(self.d,.8)['tp'],1)
    def test_groups(self):
        self.assertEqual(segments(self.d,.18,'rule').missed.sum(),1); self.assertEqual(calibration(self.d).cards.sum(),4); self.assertEqual(timeline(self.d,.18,True).found.sum(),1)
    def test_empty(self):
        self.assertEqual(summary(self.d.iloc[:0],.18)['n'],0)
    def test_figures(self):
        for d in [self.d,self.d.iloc[:0]]:
            for f in [threshold_chart(d,.18),segment_chart(d,.18,'rule'),time_chart(d,.18,True),calibration_chart(d)]: self.assertTrue(len(f.data)>0)
if __name__=='__main__': unittest.main()
