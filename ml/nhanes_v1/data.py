"""Harmonize official NHANES files without mixing survey periods."""
from pathlib import Path
import hashlib, zipfile, io
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MOD = Path(__file__).resolve().parent
OUT = MOD / 'outputs'
FEATURES = {'basic': ['age','sex_code','bmi','waist_cm'],
            'bp': ['age','sex_code','bmi','waist_cm','systolic','diastolic']}
PERIODS = {'development': ('P_', '', 'WTMECPRP'), 'validation': ('', '_L', 'WTPH2YR')}

def read_files(source, period):
    prefix, suffix, weight = PERIODS[period]
    source = Path(source)
    z = zipfile.ZipFile(source) if source.is_file() else None
    try:
        paths = z.namelist() if z else list(source.rglob('*'))
        tables, manifest = {}, {}
        for stem in ('DEMO','BMX','BPXO','DIQ','GHB'):
            name = prefix + stem + suffix + '.xpt'
            matches = [p for p in paths if Path(p).name.lower() == name.lower()]
            if len(matches) != 1:
                raise ValueError(f'Expected exactly one {name}, found {len(matches)}')
            raw = z.read(matches[0]) if z else Path(matches[0]).read_bytes()
            df = pd.read_sas(io.BytesIO(raw), format='xport')
            if df.SEQN.isna().any() or not df.SEQN.is_unique:
                raise ValueError(f'Invalid participant keys in {name}')
            tables[stem] = df
            manifest[name] = {'rows': len(df),'sha256': hashlib.sha256(raw).hexdigest()}
        return tables, manifest, weight
    finally:
        if z: z.close()

def prepare(source, period):
    t, manifest, weight = read_files(source, period)
    demo_cols = ['SEQN','RIDAGEYR','RIAGENDR','RIDEXPRG','RIDRETH3','SDMVSTRA','SDMVPSU']
    if period == 'development': demo_cols += [weight]
    lab_cols = ['SEQN','LBXGH'] + ([weight] if period == 'validation' else [])
    bp_cols = ['SEQN'] + [f'BPXO{x}{i}' for x in ('SY','DI') for i in (1,2,3)]
    d = t['DEMO'][demo_cols].copy()
    for stem, cols in [('BMX',['SEQN','BMXBMI','BMXWAIST']),('BPXO',bp_cols),('DIQ',['SEQN','DIQ010','DIQ050','DIQ070']),('GHB',lab_cols)]:
        if not t[stem].SEQN.isin(d.SEQN).all(): raise ValueError(f'Unmatched {stem} participant')
        d = d.merge(t[stem][cols],on='SEQN',how='left',validate='one_to_one')
    # Mean of available paired, positive oscillometric readings; no fabricated measurements.
    sy=d[[f'BPXOSY{i}' for i in (1,2,3)]].to_numpy(); di=d[[f'BPXODI{i}' for i in (1,2,3)]].to_numpy()
    valid=np.isfinite(sy)&np.isfinite(di)&(sy>di)&(di>0)
    count=valid.sum(axis=1)
    d['systolic']=np.divide(np.where(valid,sy,0).sum(axis=1),count,out=np.full(len(d),np.nan),where=count>0)
    d['diastolic']=np.divide(np.where(valid,di,0).sum(axis=1),count,out=np.full(len(d),np.nan),where=count>0)
    d=d.rename(columns={'RIDAGEYR':'age','RIAGENDR':'sex_code','BMXBMI':'bmi','BMXWAIST':'waist_cm','LBXGH':'hba1c','RIDRETH3':'race_code',weight:'survey_weight'})
    flow={'demographic_records':len(d)}
    def keep(label, mask):
        nonlocal d
        d=d.loc[mask].copy(); flow[label]=len(d)
    keep('age_20_plus', d.age.ge(20))
    keep('no_reported_diabetes_includes_borderline',d.DIQ010.isin([2,3]))
    keep('no_reported_glucose_lowering_medication',~(d.DIQ050.eq(1)|d.DIQ070.eq(1)))
    keep('exclude_known_pregnancy',~d.RIDEXPRG.eq(1))
    keep('observed_hba1c',d.hba1c.gt(0)&np.isfinite(d.hba1c))
    keep('positive_survey_weight',d.survey_weight.gt(0)&np.isfinite(d.survey_weight))
    missing={c:int(d[c].isna().sum()) for c in FEATURES['bp']}
    keep('complete_shared_predictors',d[FEATURES['bp']].notna().all(axis=1)&d.sex_code.isin([1,2])&d.bmi.gt(0)&d.waist_cm.gt(0))
    d['outcome']=(d.hba1c>=6.5).astype(int)
    d['sex_code']=d.sex_code.astype(int)
    d['age_group']=pd.cut(d.age,[19,39,59,np.inf],labels=['20–39','40–59','60+']).astype(str)
    audit={'files':manifest,'flow':flow,'missing_before_complete_case':missing,'positive':int(d.outcome.sum()),'negative':int((1-d.outcome).sum()),'weight_variable':weight,'borderline_included':int(d.DIQ010.eq(3).sum()),'pregnancy_status_missing':int(d.RIDEXPRG.isna().sum()),'age_topcoded_at_80':int(d.age.eq(80).sum())}
    return d.reset_index(drop=True),audit
