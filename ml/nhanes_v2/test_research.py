import unittest
import numpy as np,pandas as pd
from .data import smoking_code,prepare,FEATURES,ROOT
from .train import candidates
class TestResearch(unittest.TestCase):
    def test_smoking(self):
        result=smoking_code(pd.Series([2,1,1,1,7,1]),pd.Series([np.nan,3,1,2,np.nan,9]))
        np.testing.assert_allclose(result,[0,1,2,2,np.nan,np.nan],equal_nan=True)
    def test_no_leakage_columns(self):
        for cols in FEATURES.values():
            self.assertTrue({'outcome','hba1c','SEQN','survey_weight'}.isdisjoint(cols))
    def test_preprocessing_missing(self):
        cols=FEATURES['lifestyle']; x=pd.DataFrame([[40,1,25,90,0,200,7],[50,2,30,100,1,np.nan,8],[60,1,32,110,np.nan,500,6],[70,2,28,95,2,300,np.nan]],columns=cols)
        m=candidates(cols)['logistic'].fit(x,[0,0,1,1]); p=m.predict_proba(x)[:,1]; self.assertTrue(np.isfinite(p).all()); self.assertTrue(((p>=0)&(p<=1)).all())
    def test_cohorts(self):
        for period,n,positive in [('development',5872,207),('validation',4546,118)]:
            d,a=prepare(ROOT/'ml/datasets/nhanes.zip',ROOT/'ml/datasets/nhanes_extended.zip',period); self.assertEqual(len(d),n); self.assertEqual(d.outcome.sum(),positive); self.assertTrue(d.SEQN.is_unique); self.assertTrue(d.sitting_minutes.dropna().between(0,1439).all()); self.assertTrue(d.smoking_code.dropna().isin([0,1,2]).all())
if __name__=='__main__': unittest.main()
