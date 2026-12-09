"""Tests for composite outcome, missing labels and real cohort integrity."""
import unittest
import numpy as np
from .data import ROOT,FEATURES,HISTORY,history_outcome,prepare
class ResearchTests(unittest.TestCase):
    def test_positive_any_condition(self):
        a=np.full((5,5),2.); np.fill_diagonal(a,1.)
        np.testing.assert_equal(history_outcome(a),np.ones(5))
    def test_missing_and_unknown(self):
        np.testing.assert_equal(history_outcome([[2,2,2,2,2],[2,2,2,2,9],[2,2,2,2,7],[2,2,2,2,np.nan],[1,9,2,np.nan,7]]),[0,np.nan,np.nan,np.nan,1])
    def test_no_direct_target_leakage(self):
        for f in FEATURES.values():
            self.assertFalse(set(f)&(set(HISTORY)|{'SEQN','outcome'})); self.assertEqual(len(f),len(set(f)))
        self.assertEqual([len(f) for f in FEATURES.values()],[4,7,12])
    def test_real_cohorts(self):
        p=ROOT/'ml/datasets'; seen=set()
        for period in ('development','validation'):
            d,a=prepare(p/'nhanes.zip',p/'nhanes_extended.zip',p/'nhanes_cardiovascular.zip',period)
            self.assertTrue(d.SEQN.is_unique); self.assertFalse(seen&set(d.SEQN)); seen.update(d.SEQN)
            self.assertTrue(d.age.ge(20).all()); self.assertTrue(d[FEATURES['basic']].notna().all().all()); self.assertEqual(set(d.outcome),{0,1})
            self.assertTrue(d.loc[d.outcome.eq(0),HISTORY].eq(2).all().all()); self.assertTrue(d.loc[d.outcome.eq(1),HISTORY].eq(1).any(axis=1).all())
            self.assertEqual(a['positives'],int(d.outcome.sum())); self.assertEqual(a['n'],len(d))
if __name__=='__main__': unittest.main()
