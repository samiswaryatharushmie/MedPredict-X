"""Allowlisted local model bridge for all four research domains."""
import hashlib
import importlib
import math
import json
import platform
import sys
import joblib
import numpy as np
import pandas as pd
import sklearn
from threadpoolctl import threadpool_limits
from ml.nhanes_v2.scenario_worker import compare

MODULES = {'glycemic':'nhanes_v2','hypertension':'hypertension_v1','renal':'renal_v1','cardiovascular':'cardiovascular_v1'}

def load_bundle(domain, mode):
    if domain not in MODULES or mode not in ('basic','lifestyle','metabolic'):
        raise ValueError('Unsupported domain or mode')
    data = importlib.import_module('ml.' + MODULES[domain] + '.data')
    path = data.OUT / f'{mode}_model.joblib'
    report = json.loads((data.OUT/'results.json').read_text(encoding='utf-8'))
    versions = {'python':platform.python_version(),'pandas':pd.__version__,'numpy':np.__version__,'sklearn':sklearn.__version__}
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if report['versions'] != versions or report['modes'][mode].get('artifact_sha256', digest) != digest:
        raise RuntimeError('Artifact or environment mismatch')
    bundle = joblib.load(path) # locally trained trusted artifacts only
    target = report.get('target') or report['protocol']['target']
    if bundle['versions'] != versions or list(bundle['features']) != list(data.FEATURES[mode]) or bundle['target'] != target or bundle['selected'] != report['modes'][mode]['selected']:
        raise RuntimeError('Bundle metadata mismatch')
    return bundle, digest, versions

def validate(bundle, row):
    if set(row) != set(bundle['features']): raise ValueError('Feature mismatch')
    for key,value in row.items():
        lo,hi=bundle['ranges'][key]
        if not np.isfinite(value) or not lo <= value <= hi: raise ValueError('Outside development range')
    if row['age']<20 or row['age']!=int(row['age']) or row['sex_code'] not in (1,2): raise ValueError('Invalid demographic code')
    if 'smoking_code' in row and row['smoking_code'] not in (0,1,2): raise ValueError('Invalid smoking code')
    if 'systolic' in row and row['systolic'] <= row['diastolic']: raise ValueError('Invalid BP pair')
    if 'hdl_cholesterol' in row and row['hdl_cholesterol'] > row['total_cholesterol']: raise ValueError('Invalid lipid pair')

def exact_explain(bundle, values):
    """Same interventional Shapley calculation, bounded vectorized batches."""
    names=bundle['features']; n=len(names)
    bg=bundle['background'][names].to_numpy(dtype=float)
    v=np.array([values[k] for k in names],dtype=float)
    masks=np.arange(1<<n,dtype=np.int64); probs=np.empty(len(masks))
    for start in range(0,len(masks),128):
        batch=masks[start:start+128]
        selected=(batch[:,None] & (1<<np.arange(n)))!=0
        rows=np.where(selected[:,None,:],v[None,None,:],bg[None,:,:]).reshape(-1,n)
        probs[start:start+len(batch)]=bundle['model'].predict_proba(pd.DataFrame(rows,columns=names))[:,1].reshape(len(batch),len(bg)).mean(axis=1)
    sizes=np.array([int(m).bit_count() for m in masks]); weights=np.array([math.factorial(k)*math.factorial(n-k-1)/math.factorial(n) for k in range(n)])
    phi={}
    for i,key in enumerate(names):
        absent=masks[(masks & (1<<i))==0]
        phi[key]=float(np.sum(weights[sizes[absent]]*(probs[absent|(1<<i)]-probs[absent])))
    return {'target':bundle['target'],'model':bundle['selected'],'baseline_probability':float(probs[0]),'probability':float(probs[-1]),'contributions':phi,'additivity_error':float(probs[-1]-probs[0]-sum(phi.values())),'warning':'Synthetic research demonstration; not diagnosis, future risk or medical advice. Shapley values are not causal.'}

def execute(payload):
    bundle,digest,versions=load_bundle(payload['domain'],payload['mode'])
    with threadpool_limits(limits=1):
        if payload['operation']=='explain':
            validate(bundle,payload['features'])
            result=exact_explain(bundle,payload['features'])
            result.update(artifact_sha256=digest,versions=versions)
            return result
        if payload['operation']=='scenario':
            a,b=payload['baseline'],payload['alternative']
            validate(bundle,a);validate(bundle,b)
            p,q=compare(bundle,a,b)
            return {'baseline_probability':p,'alternative_probability':q,'delta':q-p,'model':bundle['selected'],'target':bundle['target'],'artifact_sha256':digest}
        raise ValueError('Unsupported operation')

if __name__=='__main__':
    try:
        print(json.dumps({'result':execute(json.loads(sys.stdin.read(8192)))},allow_nan=False))
    except ValueError:
        print(json.dumps({'error':'invalid_features'}))
    except Exception:
        print(json.dumps({'error':'model_unavailable'}))
