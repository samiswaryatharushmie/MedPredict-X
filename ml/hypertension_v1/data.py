"""Prepare a new cohort, independent of diabetes eligibility."""
from pathlib import Path
import hashlib,io,zipfile
import numpy as np
import pandas as pd
from ml.nhanes_v2.data import read_extended,smoking_code
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent/'outputs'
BASIC=['age','sex_code','bmi','waist_cm']
LIFESTYLE=BASIC+['smoking_code','sitting_minutes','sleep_hours']
FEATURES={'basic':BASIC,'lifestyle':LIFESTYLE,'metabolic':LIFESTYLE+['total_cholesterol','hdl_cholesterol','hba1c']}
TARGET='Mean measured SBP >=130 or DBP >=80 mmHg in selected adults aged 20+ without reported hypertension; not diagnosis or future risk'
def read(source,period,stem):
    name=('P_'+stem if period=='development' else stem+'_L')+'.xpt'
    with zipfile.ZipFile(source) as z:
        matches=[n for n in z.namelist() if Path(n).name.lower()==name.lower()]
        if len(matches)!=1: raise ValueError(f'Expected exactly one {name}')
        raw=z.read(matches[0]); d=pd.read_sas(io.BytesIO(raw),format='xport',encoding='ISO-8859-1')
    if d.SEQN.isna().any() or not d.SEQN.is_unique: raise ValueError(f'Invalid IDs in {name}')
    return d,{name:{'rows':len(d),'sha256':hashlib.sha256(raw).hexdigest()}}
def bp_outcome(sy,di):
    sy=np.asarray(sy,float); di=np.asarray(di,float)
    valid=np.isfinite(sy)&np.isfinite(di)&(sy>di)&(di>0); n=valid.sum(axis=1)
    def avg(a): return np.divide(np.where(valid,a,0).sum(axis=1),n,out=np.full(len(n),np.nan),where=n>0)
    s,d=avg(sy),avg(di)
    return n,s,d,np.where(n>=2,((s>=130)|(d>=80)).astype(float),np.nan)
def prepare(base,extended,hypertension,period):
    if period not in ('development','validation'): raise ValueError('Unknown period')
    d,manifest=read(base,period,'DEMO'); weight='WTMECPRP' if period=='development' else 'WTMEC2YR'
    d=d[['SEQN','RIDAGEYR','RIAGENDR','RIDEXPRG','RIDRETH3',weight]].copy()
    med='BPQ050A' if period=='development' else 'BPQ150'
    sy=[f'BPXOSY{i}' for i in (1,2,3)]; di=[f'BPXODI{i}' for i in (1,2,3)]
    for source,stem,cols in [(base,'BMX',['BMXBMI','BMXWAIST']),(base,'BPXO',sy+di),(base,'GHB',['LBXGH']),(hypertension,'BPQ',['BPQ020',med])]:
        t,m=read(source,period,stem); manifest.update(m)
        if not t.SEQN.isin(d.SEQN).all(): raise ValueError(f'Unmatched IDs in {stem}')
        d=d.merge(t[['SEQN']+cols],on='SEQN',how='left',validate='one_to_one')
    tables,m=read_extended(extended,period); manifest.update(m)
    for stem,t in tables.items():
        if not t.SEQN.isin(d.SEQN).all(): raise ValueError(f'Unmatched IDs in {stem}')
        d=d.merge(t,on='SEQN',how='left',validate='one_to_one')
    d=d.rename(columns={'RIDAGEYR':'age','RIAGENDR':'sex_code','BMXBMI':'bmi','BMXWAIST':'waist_cm','LBXGH':'hba1c','RIDRETH3':'race_code',weight:'exam_weight'})
    d['paired_readings'],d['mean_sbp'],d['mean_dbp'],d['outcome']=bp_outcome(d[sy],d[di])
    d['smoking_code']=smoking_code(d.SMQ020,d.SMQ040)
    d['sitting_minutes']=d.PAD680.where(d.PAD680.between(0,1439))
    d['sleep_hours']=(5*d.SLD012.where(d.SLD012.between(2,14))+2*d.SLD013.where(d.SLD013.between(2,14)))/7
    for src,dest in [('LBXTC','total_cholesterol'),('LBDHDD','hdl_cholesterol'),('hba1c','hba1c')]:
        d[dest]=d[src].where(d[src].gt(0)&np.isfinite(d[src]))
    flow={'demographics':len(d)}
    def keep(label,mask):
        nonlocal d
        d=d.loc[mask].copy(); flow[label]=len(d)
    keep('age_20_plus',d.age.ge(20)); keep('explicit_no_reported_hypertension',d.BPQ020.eq(2))
    # Structural skips are expected; not proof of no medications from other indications.
    keep('no_conflicting_medication_response',d[med].isna()|d[med].eq(2))
    keep('exclude_known_pregnancy',~d.RIDEXPRG.eq(1)); keep('at_least_two_paired_bp_readings',d.outcome.notna())
    keep('positive_exam_weight',d.exam_weight.gt(0)&np.isfinite(d.exam_weight))
    keep('complete_basic_features',d[BASIC].notna().all(axis=1)&d.sex_code.isin([1,2])&d.bmi.gt(0)&d.waist_cm.gt(0))
    d['outcome']=d.outcome.astype(int); d['age_group']=pd.cut(d.age,[19,39,59,np.inf],labels=['20-39','40-59','60+']).astype(str)
    audit={'files':manifest,'flow':flow,'n':len(d),'positives':int(d.outcome.sum()),'missing':{k:int(d[k].isna().sum()) for k in FEATURES['metabolic']},'medication_variable':med,'readings':{str(k):int(v) for k,v in d.paired_readings.value_counts().items()}}
    return d.reset_index(drop=True),audit
