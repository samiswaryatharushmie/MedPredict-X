"""Extend the Update 03 cohort, preserving its eligibility rules."""
from pathlib import Path
import hashlib,io,zipfile
import numpy as np
import pandas as pd
from ml.nhanes_v1.data import prepare as prepare_base, PERIODS, ROOT
OUT=Path(__file__).resolve().parent/'outputs'
BASIC=['age','sex_code','bmi','waist_cm']
LIFESTYLE=BASIC+['smoking_code','sitting_minutes','sleep_hours']
FEATURES={'basic':BASIC,'lifestyle':LIFESTYLE,'metabolic':LIFESTYLE+['systolic','diastolic','total_cholesterol','hdl_cholesterol']}
COLUMNS={'SMQ':['SMQ020','SMQ040'],'PAQ':['PAD680'],'SLQ':['SLD012','SLD013'],'TCHOL':['LBXTC'],'HDL':['LBDHDD']}
def read_extended(source,period):
    prefix,suffix,_=PERIODS[period]; tables,manifest={},{}
    with zipfile.ZipFile(source) as z:
        for stem,cols in COLUMNS.items():
            name=prefix+stem+suffix+'.xpt'; matches=[p for p in z.namelist() if Path(p).name.lower()==name.lower()]
            if len(matches)!=1: raise ValueError(f'Expected one {name}, found {len(matches)}')
            raw=z.read(matches[0]); d=pd.read_sas(io.BytesIO(raw),format='xport',encoding='ISO-8859-1')
            if d.SEQN.isna().any() or not d.SEQN.is_unique: raise ValueError(f'Invalid participant IDs: {name}')
            tables[stem]=d[['SEQN']+cols].copy(); manifest[name]={'rows':len(d),'sha256':hashlib.sha256(raw).hexdigest()}
    return tables,manifest

def smoking_code(ever,now):
    return pd.Series(np.select([ever.eq(2),ever.eq(1)&now.eq(3),ever.eq(1)&now.isin([1,2])],[0.,1.,2.],default=np.nan),index=ever.index)

def prepare(base,extended,period):
    d,audit=prepare_base(base,period); tables,manifest=read_extended(extended,period); n=len(d)
    for t in tables.values(): d=d.merge(t,on='SEQN',how='left',validate='one_to_one')
    if len(d)!=n: raise ValueError('Cohort changed')
    d['smoking_code']=smoking_code(d.SMQ020,d.SMQ040)
    sit=d.PAD680.where(d.PAD680.between(0,1439)); d['sitting_minutes']=sit.mask(sit.abs()<1e-10,0)
    d['sleep_hours']=(5*d.SLD012.where(d.SLD012.between(2,14))+2*d.SLD013.where(d.SLD013.between(2,14)))/7
    d['total_cholesterol']=d.LBXTC.where(d.LBXTC.gt(0)&np.isfinite(d.LBXTC)); d['hdl_cholesterol']=d.LBDHDD.where(d.LBDHDD.gt(0)&np.isfinite(d.LBDHDD))
    audit['extended_files']=manifest; audit['extended_missing']={c:int(d[c].isna().sum()) for c in FEATURES['metabolic']}; audit['complete_extended']=int(d[FEATURES['metabolic']].notna().all(axis=1).sum())
    return d,audit
