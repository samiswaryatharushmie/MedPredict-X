"""Complete renal outcomes; no renal laboratory inputs to the model."""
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
TARGET='Single-visit eGFR <60 mL/min/1.73m2 or uACR >=30 mg/g in selected adults 20+ without reported weak/failing kidneys; not CKD diagnosis or future risk'
def egfr_2021(creatinine,age,sex):
    c,a,s=np.broadcast_arrays(np.asarray(creatinine,float),np.asarray(age,float),np.asarray(sex,float))
    valid=np.isfinite(c)&(c>0)&np.isfinite(a)&(a>=18)&np.isin(s,[1,2]); female=s==2
    ratio=np.where(valid,c,np.nan)/np.where(female,.7,.9)
    return np.where(valid,142*np.minimum(ratio,1)**np.where(female,-.241,-.302)*np.maximum(ratio,1)**-1.2*.9938**a*np.where(female,1.012,1),np.nan)
def renal_outcome(g,acr):
    g,acr=np.broadcast_arrays(np.asarray(g,float),np.asarray(acr,float))
    return np.where(np.isfinite(g)&(g>0)&np.isfinite(acr)&(acr>=0),((g<60)|(acr>=30)).astype(float),np.nan)
def old_method_acr(albumin,urine_creatinine):
    a,c=np.broadcast_arrays(np.asarray(albumin,float),np.asarray(urine_creatinine,float))
    # CDC backward assay bridge (albumin mg/L); truncate negative estimated concentrations to zero.
    return np.divide(100*np.maximum(0,-1.643+1.189*a),c,out=np.full(a.shape,np.nan),where=np.isfinite(a)&(a>=0)&np.isfinite(c)&(c>0))
def prepare(base,extended,kidney,period):
    if period not in ('development','validation'): raise ValueError('Unknown period')
    d,manifest=read(base,period,'DEMO'); w='WTMECPRP' if period=='development' else 'WTMEC2YR'
    d=d[['SEQN','RIDAGEYR','RIAGENDR','RIDEXPRG','RIDRETH3',w]].copy()
    sy=[f'BPXOSY{i}' for i in (1,2,3)]; di=[f'BPXODI{i}' for i in (1,2,3)]
    for source,stem,cols in [(base,'BMX',['BMXBMI','BMXWAIST']),(base,'BPXO',sy+di),(base,'GHB',['LBXGH']),(kidney,'ALB_CR',['URDACT','URXUMA','URXUCR']),(kidney,'BIOPRO',['LBXSCR']+(['WTPH2YR'] if period=='validation' else [])),(kidney,'KIQ_U',['KIQ022','KIQ025'])]:
        t,m=read(source,period,stem); manifest.update(m)
        if not t.SEQN.isin(d.SEQN).all(): raise ValueError(f'Unmatched IDs in {stem}')
        d=d.merge(t[['SEQN']+cols],on='SEQN',how='left',validate='one_to_one')
    tables,m=read_extended(extended,period); manifest.update(m)
    for stem,t in tables.items():
        if not t.SEQN.isin(d.SEQN).all(): raise ValueError(f'Unmatched IDs in {stem}')
        d=d.merge(t,on='SEQN',how='left',validate='one_to_one')
    d=d.rename(columns={'RIDAGEYR':'age','RIAGENDR':'sex_code','BMXBMI':'bmi','BMXWAIST':'waist_cm','LBXGH':'hba1c','RIDRETH3':'race_code',w:'exam_weight','LBXSCR':'serum_creatinine','URDACT':'uacr'})
    n,s,b,_=bp_outcome(d[sy],d[di]); d['systolic']=np.where(n>=2,s,np.nan); d['diastolic']=np.where(n>=2,b,np.nan)
    d['egfr']=egfr_2021(d.serum_creatinine,d.age,d.sex_code); d['outcome']=renal_outcome(d.egfr,d.uacr)
    d['smoking_code']=smoking_code(d.SMQ020,d.SMQ040); d['sitting_minutes']=d.PAD680.where(d.PAD680.between(0,1439))
    d['sleep_hours']=(5*d.SLD012.where(d.SLD012.between(2,14))+2*d.SLD013.where(d.SLD013.between(2,14)))/7
    for src,dest in [('LBXTC','total_cholesterol'),('LBDHDD','hdl_cholesterol'),('hba1c','hba1c')]: d[dest]=d[src].where(d[src].gt(0)&np.isfinite(d[src]))
    flow={'demographics':len(d)}
    def keep(label,mask):
        nonlocal d
        d=d.loc[mask].copy(); flow[label]=len(d)
    keep('age_20_plus',d.age.ge(20)); keep('explicit_no_reported_weak_failing_kidneys',d.KIQ022.eq(2)); keep('no_conflicting_dialysis_response',d.KIQ025.isna()|d.KIQ025.eq(2)); keep('exclude_known_pregnancy',~d.RIDEXPRG.eq(1))
    keep('positive_exam_weight',d.exam_weight.gt(0)&np.isfinite(d.exam_weight)); keep('complete_renal_outcome',d.outcome.notna()); keep('complete_basic_features',np.isfinite(d[BASIC]).all(axis=1)&d.sex_code.isin([1,2])&d.bmi.gt(0)&d.waist_cm.gt(0))
    d['outcome']=d.outcome.astype(int); d['albuminuria']=(d.uacr>=30).astype(int); d['low_egfr']=(d.egfr<60).astype(int)
    d['age_group']=pd.cut(d.age,[19,39,59,np.inf],labels=['20-39','40-59','60+']).astype(str)
    d['bridge_outcome']=renal_outcome(d.egfr,old_method_acr(d.URXUMA,d.URXUCR)) if period=='validation' else d.outcome.astype(float)
    audit={'files':manifest,'flow':flow,'n':len(d),'positives':int(d.outcome.sum()),'missing':{k:int(d[k].isna().sum()) for k in FEATURES['metabolic']},'components':{'albuminuria':int(d.albuminuria.sum()),'low_egfr':int(d.low_egfr.sum()),'both':int((d.albuminuria&d.low_egfr).sum())},'bridge_available':int(d.bridge_outcome.notna().sum()),'bridge_changed':int((d.bridge_outcome.notna()&d.bridge_outcome.ne(d.outcome)).sum())}
    return d.reset_index(drop=True),audit
