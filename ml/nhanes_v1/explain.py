"""Exact interventional Shapley values on the probability scale, relative to a fixed training background."""
import argparse, math, json
from pathlib import Path
import joblib, numpy as np, pandas as pd
from .data import OUT

def explain(bundle, values):
    names=bundle['features']; bg=bundle['background']; model=bundle['model']; n=len(names)
    if set(values)!=set(names): raise ValueError('Provide precisely the model input features')
    for k in names:
        v=float(values[k]); lo,hi=bundle['ranges'][k]
        if not np.isfinite(v) or not lo<=v<=hi: raise ValueError(f'{k} outside observed development range')
    if values['sex_code'] not in (1,2): raise ValueError('sex_code must be 1 or 2')
    if 'systolic' in values and values['systolic']<=values['diastolic']: raise ValueError('Invalid BP pair')
    blocks=[]
    for mask in range(1<<n):
        b=bg.copy()
        for i,k in enumerate(names):
            if mask&(1<<i): b[k]=float(values[k])
        blocks.append(b)
    probs=model.predict_proba(pd.concat(blocks,ignore_index=True))[:,1].reshape(1<<n,len(bg)).mean(axis=1)
    phi={}
    for i,k in enumerate(names):
        phi[k]=float(sum(math.factorial(m.bit_count())*math.factorial(n-m.bit_count()-1)/math.factorial(n)*(probs[m|(1<<i)]-probs[m]) for m in range(1<<n) if not m&(1<<i)))
    return {'target':bundle['target'],'model':bundle['selected'],'baseline_probability':float(probs[0]),'probability':float(probs[-1]),'contributions':phi,'additivity_error':float(probs[-1]-probs[0]-sum(phi.values())),'warning':'Synthetic research demonstration; not diagnosis, future risk or medical advice. Shapley values are not causal.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--mode',choices=['basic','bp'],default='bp'); p.add_argument('--output',type=Path,default=OUT); a=p.parse_args()
    # Only load artifacts generated locally by the trusted training script. Never load arbitrary joblib files.
    b=joblib.load(a.output/f'{a.mode}_model.joblib'); v={'age':50,'sex_code':2,'bmi':30,'waist_cm':100,'systolic':130,'diastolic':80}
    print(json.dumps(explain(b,{k:v[k] for k in b['features']}),indent=2))
