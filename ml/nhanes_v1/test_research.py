import unittest, os
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from .data import prepare, FEATURES, ROOT
from .train import threshold_for, metrics
from .explain import explain

class ResearchTests(unittest.TestCase):
    def test_threshold(self):
        y=[0,0,0,1,1,1,1,1]; p=[.01,.02,.07,.04,.1,.2,.3,.4]; t=threshold_for(y,p); self.assertAlmostEqual(t,.1); self.assertAlmostEqual(metrics(y,p,t)['sensitivity'],.8)
    def test_no_target_leakage(self):
        for cols in FEATURES.values(): self.assertTrue(set(cols).isdisjoint({'hba1c','outcome','SEQN','survey_weight','DIQ010','race_code'}))
    def test_shap_additivity(self):
        x=pd.DataFrame({'age':[20.,30.,50.,60.],'sex_code':[1,2,1,2]}); model=LogisticRegression().fit(x,[0,0,1,1]); b={'model':model,'features':list(x),'background':x,'ranges':{'age':[20,60],'sex_code':[1,2]},'selected':'test','target':'test'}
        r=explain(b,{'age':50,'sex_code':1}); self.assertLess(abs(r['additivity_error']),1e-10)
        with self.assertRaises(ValueError): explain(b,{'age':19,'sex_code':1})
    def test_uploaded_cohorts(self):
        src=Path(os.environ.get('NHANES_SOURCE',str(ROOT/'ml/datasets/nhanes.zip')))
        if not src.exists(): self.skipTest('Set NHANES_SOURCE or place ZIP in ml/datasets')
        a,aa=prepare(src,'development'); b,bb=prepare(src,'validation')
        self.assertTrue(a.SEQN.is_unique and b.SEQN.is_unique); self.assertFalse(set(a.SEQN)&set(b.SEQN)); self.assertEqual(aa['weight_variable'],'WTMECPRP'); self.assertEqual(bb['weight_variable'],'WTPH2YR')
        for d in [a,b]:
            self.assertTrue(d.age.ge(20).all()); self.assertTrue(d.DIQ010.isin([2,3]).all()); self.assertTrue((d.outcome==(d.hba1c>=6.5)).all()); self.assertFalse(d[FEATURES['bp']].isna().any().any())

if __name__=='__main__': unittest.main()
