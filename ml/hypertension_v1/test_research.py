import unittest
import numpy as np
from .data import ROOT,FEATURES,bp_outcome,prepare
class ResearchTests(unittest.TestCase):
    def test_thresholds(self):
        n,s,d,y=bp_outcome([[130,130],[120,120],[120,120],[130,np.nan]],[[70,70],[80,80],[79,79],[70,np.nan]])
        np.testing.assert_equal(y,[1,1,0,np.nan])
    def test_invalid_pairs(self):
        n,s,d,y=bp_outcome([[120,60,130]],[[70,80,75]])
        self.assertEqual(n[0],2); self.assertEqual(s[0],125); self.assertEqual(y[0],0)
    def test_no_leakage(self):
        for f in FEATURES.values():
            self.assertFalse(set(f)&{'mean_sbp','mean_dbp','systolic','diastolic','BPQ020','BPQ150','BPQ050A','outcome','SEQN'})
            self.assertEqual(len(set(f)),len(f))
    def test_real_cohorts(self):
        p=ROOT/'ml/datasets'; seen=set()
        for period in ('development','validation'):
            d,a=prepare(p/'nhanes.zip',p/'nhanes_extended.zip',p/'nhanes_hypertension.zip',period)
            self.assertTrue(d.SEQN.is_unique); self.assertFalse(seen&set(d.SEQN)); seen.update(d.SEQN)
            self.assertTrue(d.age.ge(20).all()); self.assertTrue(d.BPQ020.eq(2).all()); self.assertTrue(d.paired_readings.ge(2).all())
            self.assertTrue(d[FEATURES['basic']].notna().all().all()); self.assertEqual(set(d.outcome),{0,1}); self.assertEqual(a['positives'],d.outcome.sum())
            np.testing.assert_equal(d.outcome.to_numpy(),((d.mean_sbp>=130)|(d.mean_dbp>=80)).astype(int).to_numpy())
if __name__=='__main__': unittest.main()
