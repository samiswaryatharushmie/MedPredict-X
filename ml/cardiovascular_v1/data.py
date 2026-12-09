"""Self-reported cardiovascular history; cross-sectional classification."""
from pathlib import Path
import numpy as np
import pandas as pd
from ml.hypertension_v1.data import read,bp_outcome
from ml.nhanes_v2.data import read_extended,smoking_code
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent/'outputs'
BASIC=['age','sex_code','bmi','waist_cm']
LIFESTYLE=BASIC+['smoking_code','sitting_minutes','sleep_hours']
FEATURES={'basic':BASIC,'lifestyle':LIFESTYLE,'metabolic':LIFESTYLE+['systolic','diastolic','hba1c','total_cholesterol','hdl_cholesterol']}
TARGET='Reported history of heart failure, coronary heart disease, angina, heart attack or stroke in selected adults 20+; not diagnosis or future risk'
HISTORY=['MCQ160'+c for c in 'BCDEF']
def history_outcome(values):
    a=np.asarray(values,float)
    return np.where((a==1).any(axis=1),1.,np.where((a==2).all(axis=1),0.,np.nan))
def prepare(base,extended,cardiovascular,period):
    if period not in ('development','validation'): raise ValueError('Unknown period')
    d,manifest=read(base,period,'DEMO'); w='WTMECPRP' if period=='development' else 'WTMEC2YR'
    d=d[['SEQN','RIDAGEYR','RIAGENDR','RIDEXPRG','RIDRETH3',w]].copy()
    sy=[f'BPXOSY{i}' for i in (1,2,3)]; di=[f'BPXODI{i}' for i in (1,2,3)]
    for source,stem,cols in [(base,'BMX',['BMXBMI','BMXWAIST']),(base,'BPXO',sy+di),(base,'GHB',['LBXGH']),(cardiovascular,'MCQ',HISTORY)]:
        t,m=read(source,period,stem); manifest.update(m)
        if not t.SEQN.isin(d.SEQN).all(): raise ValueError(f'Unmatched IDs in {stem}')
        d=d.merge(t[['SEQN']+cols],on='SEQN',how='left',validate='one_to_one')
    tables,m=read_extended(extended,period); manifest.update(m)
    for stem,t in tables.items():
        if not t.SEQN.isin(d.SEQN).all(): raise ValueError(f'Unmatched IDs in {stem}')
        d=d.merge(t,on='SEQN',how='left',validate='one_to_one')
    d=d.rename(columns={'RIDAGEYR':'age','RIAGENDR':'sex_code','BMXBMI':'bmi','BMXWAIST':'waist_cm','LBXGH':'hba1c','RIDRETH3':'race_code',w:'exam_weight'})
    n,s,b,_=bp_outcome(d[sy],d[di]); d['systolic']=np.where(n>=2,s,np.nan); d['diastolic']=np.where(n>=2,b,np.nan)
    d['outcome']=history_outcome(d[HISTORY])
    d['smoking_code']=smoking_code(d.SMQ020,d.SMQ040); d['sitting_minutes']=d.PAD680.where(d.PAD680.between(0,1439))
    d['sleep_hours']=(5*d.SLD012.where(d.SLD012.between(2,14))+2*d.SLD013.where(d.SLD013.between(2,14)))/7
    for src,dest in [('LBXTC','total_cholesterol'),('LBDHDD','hdl_cholesterol'),('hba1c','hba1c')]: d[dest]=d[src].where(d[src].gt(0)&np.isfinite(d[src]))
    flow={'demographics':len(d)}
    def keep(label,mask):
        nonlocal d
        d=d.loc[mask].copy(); flow[label]=len(d)
    keep('age_20_plus',d.age.ge(20)); keep('exclude_known_pregnancy',~d.RIDEXPRG.eq(1))
    keep('positive_exam_weight',d.exam_weight.gt(0)&np.isfinite(d.exam_weight)); keep('known_history_outcome',d.outcome.notna()); keep('complete_basic_features',np.isfinite(d[BASIC]).all(axis=1)&d.sex_code.isin([1,2])&d.bmi.gt(0)&d.waist_cm.gt(0))
    d['outcome']=d.outcome.astype(int)
    d['age_group']=pd.cut(d.age,[19,39,59,np.inf],labels=['20-39','40-59','60+']).astype(str)
    audit={'files':manifest,'flow':flow,'n':len(d),'positives':int(d.outcome.sum()),'missing':{k:int(d[k].isna().sum()) for k in FEATURES['metabolic']},'components':{k:int(d[k].eq(1).sum()) for k in HISTORY},'partial_positive':int((d.outcome.eq(1)&~d[HISTORY].isin([1,2]).all(axis=1)).sum())}
    return d.reset_index(drop=True),audit
