"""Development-only selection, followed by later-period evaluation."""
import argparse,json,platform,hashlib
from pathlib import Path
import joblib,numpy as np,pandas as pd,sklearn
from sklearn.model_selection import StratifiedKFold,cross_val_predict
from threadpoolctl import threadpool_limits
from ml.nhanes_v2.train import candidates
from ml.nhanes_v1.train import metrics,threshold_for,calibration,intervals
from .data import ROOT,OUT,FEATURES,TARGET,prepare
from .report import write_report
SEED=42

def run(base,extended,cardiovascular,output):
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    dev,a=prepare(base,extended,cardiovascular,'development'); y=dev.outcome
    r={'target':TARGET,'protocol':{ 'cohort':'Adults 20+ with positive exam weight, known reported history outcome and complete basic features; exclude known pregnancy. Additional missing predictors imputed within folds. No diabetes, kidney or hypertension exclusion.','outcome':'Any yes among five reported clinician-diagnosed history items; negative only if all five explicitly no. Other responses unknown unless an explicit yes exists. All history items excluded from inputs.', 'selection':'Lowest pooled development 5-fold OOF Brier score; inner 3-fold sigmoid calibration where applicable. Threshold selected for >=80% development OOF sensitivity.','evaluation':'2021-2023 later-period, new outcome but survey periods previously used for other research; no external clinical or local population validation.','weighting':'Unweighted sample-based results. No national prevalence estimate or survey-design inference. Blood-test missingness may affect results.','uncertainty':'IID bootstrap conditional on fitted models, not survey-design or training uncertainty.','limitations':'Cross-sectional classification of reported history; survivor and recall bias; current measurements may reflect disease or treatment after diagnosis; unknown pregnancy retained; no causal, screening or prospective claims. Composite combines heterogeneous conditions.'},'development':a,'versions':{'python':platform.python_version(),'pandas':pd.__version__,'numpy':np.__version__,'sklearn':sklearn.__version__},'modes':{}}
    trained={}
    with threadpool_limits(limits=1):
        for mode,features in FEATURES.items():
            x=dev[features]; scores=[]; preds={}; models=candidates(features)
            # Compare three distinct algorithms and calibrated logistic regression.
            for name in ('logistic','random_forest','hist_gradient','logistic_sigmoid'):
                model=models[name]; p=cross_val_predict(model,x,y,cv=StratifiedKFold(5,shuffle=True,random_state=SEED),method='predict_proba',n_jobs=1)[:,1]
                preds[name]=p; scores.append({'model':name,**metrics(y,p,.5)})
            best=min(scores,key=lambda v:(v['brier'],v['model']))['model']; p=preds[best]; t=threshold_for(y,p,.8)
            complete=x.dropna(); bg=complete.sample(n=min(32,len(complete)),random_state=SEED).reset_index(drop=True)
            bundle={'model':models[best].fit(x,y),'features':features,'threshold':t,'background':bg,'selected':best,'ranges':{c:[float(x[c].min()),float(x[c].max())] for c in features},'target':TARGET,'versions':r['versions']}
            trained[mode]=bundle; r['modes'][mode]={'selected':best,'features':features,'candidates':scores,'threshold':t,'development_oof':metrics(y,p,t)}
            print(mode,best,'development threshold',t,flush=True)
        val,b=prepare(base,extended,cardiovascular,'validation'); r['later_period']=b
        if set(dev.SEQN)&set(val.SEQN): raise ValueError('Overlapping IDs')
        yy=val.outcome; r['constant_baseline']=metrics(yy,np.full(len(val),y.mean()),.5)
        for mode,bundle in trained.items():
            p=bundle['model'].predict_proba(val[bundle['features']])[:,1]; t=bundle['threshold']; m=r['modes'][mode]
            m['later_period']=metrics(yy,p,t); m['calibration']=calibration(yy,p); m['ci_iid']=intervals(yy,p,t); m['subgroups']={}
            for field in ['age_group','sex_code','race_code']:
                for group in val[field].dropna().unique():
                    mask=val[field].eq(group).to_numpy(); sub=yy[mask]; m['subgroups'][f'{field}={group}']=metrics(sub,p[mask],t) if len(sub)>=50 and sub.sum()>=10 and (1-sub).sum()>=10 else {'n':len(sub),'positives':int(sub.sum()),'suppressed':'Sparse subgroup'}
            path=output/f'{mode}_model.joblib'; joblib.dump(bundle,path); m['artifact_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
            print(mode,m['later_period'],flush=True)
    (output/'results.json').write_text(json.dumps(r,indent=2,allow_nan=False),encoding='utf-8'); write_report(r,output/'report.html'); print('CARDIOVASCULAR RESEARCH COMPLETE',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--base',type=Path,default=ROOT/'ml/datasets/nhanes.zip'); p.add_argument('--extended',type=Path,default=ROOT/'ml/datasets/nhanes_extended.zip'); p.add_argument('--cardiovascular',type=Path,default=ROOT/'ml/datasets/nhanes_cardiovascular.zip'); p.add_argument('--output',type=Path,default=OUT); a=p.parse_args(); run(a.base,a.extended,a.cardiovascular,a.output)
