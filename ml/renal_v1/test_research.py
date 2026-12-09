"""Data and outcome regression tests using the supplied survey archives."""
import unittest
import numpy as np
from .data import ROOT,FEATURES,egfr_2021,renal_outcome,old_method_acr,prepare
class ResearchTests(unittest.TestCase):
    def test_equation(self):
        np.testing.assert_allclose(egfr_2021([.7,.9],[50,50],[2,1]),[142*.9938**50*1.012,142*.9938**50])
        np.testing.assert_allclose(egfr_2021([1.4,1.8],[50,50],[2,1]),[142*2**-1.2*.9938**50*1.012,142*2**-1.2*.9938**50])
        self.assertTrue(np.isnan(egfr_2021([0,-1,1,1],[50,50,17,50],[2,1,2,3])).all())
    def test_outcome_boundaries_and_missing(self):
        np.testing.assert_equal(renal_outcome([59.9,60,60,75,np.nan,50,75],[5,29.99,30,0,40,np.nan,-1]),[1,0,1,0,np.nan,np.nan,np.nan])
    def test_bridge(self):
        np.testing.assert_allclose(old_method_acr([20,0.01],[100,100]),[22.137,0]); self.assertTrue(np.isnan(old_method_acr([20],[0])).all())
    def test_no_direct_target_leakage(self):
        for f in FEATURES.values():
            self.assertFalse(set(f)&{'serum_creatinine','uacr','egfr','URXUMA','URXUCR','URDACT','LBXSCR','outcome','albuminuria','low_egfr','bridge_outcome','KIQ022','KIQ025','SEQN'})
            self.assertEqual(len(f),len(set(f)))
    def test_real_cohorts(self):
        p=ROOT/'ml/datasets'; seen=set()
        for period in ('development','validation'):
            d,a=prepare(p/'nhanes.zip',p/'nhanes_extended.zip',p/'nhanes_kidney.zip',period)
            self.assertTrue(d.SEQN.is_unique); self.assertFalse(seen&set(d.SEQN)); seen.update(d.SEQN)
            self.assertTrue(d.age.ge(20).all()); self.assertTrue(d.KIQ022.eq(2).all()); self.assertTrue(d[FEATURES['basic']].notna().all().all()); self.assertEqual(set(d.outcome),{0,1})
            np.testing.assert_equal(d.outcome.to_numpy(),((d.egfr<60)|(d.uacr>=30)).astype(int).to_numpy())
            np.testing.assert_allclose(d.uacr,100*d.URXUMA/d.URXUCR,atol=.00501,rtol=0)
            self.assertEqual(a['positives'],int(d.outcome.sum())); self.assertEqual(a['positives'],a['components']['albuminuria']+a['components']['low_egfr']-a['components']['both'])
if __name__=='__main__': unittest.main()
