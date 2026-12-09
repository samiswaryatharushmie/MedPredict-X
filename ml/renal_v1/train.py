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

def run(base,extended,kidney,output):
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    dev,a=prepare(base,extended,kidney,'development'); y=dev.outcome
    r={'target':TARGET, 'protocol':{'cohort':'Adults 20+ explicitly reporting no weak/failing kidneys (KIQ022=2), exclude known pregnancy and contradictory dialysis reports; positive examination weight, both renal outcomes and complete basic features. No diabetes or hypertension exclusion. Missing additional predictors imputed inside folds.','outcome':'Single-visit 2021 CKD-EPI eGFR <60 or published uACR >=30. Serum/urine creatinine, albumin and derived outcomes excluded from inputs. Age and sex are also equation components; separate ablation and albuminuria-only analyses are included.','selection':'Lowest pooled development 5-fold OOF Brier score; inner 3-fold sigmoid calibration where applicable. Threshold selected for >=80% development OOF sensitivity.','evaluation':'2021-2023 exploratory later-period evaluation; no independent clinical or local population validation.','weighting':'Unweighted sample-based analysis; no national prevalence estimate or complex-survey inference. Later period phlebotomy weights not used.','uncertainty':'IID bootstrap conditional on fixed fitted models, not survey-design or training uncertainty.','assay':'Primary outcome uses published uACR. Sensitivity analysis applies CDC backward albumin bridge to later-period albumin (-1.643 + 1.189 * mg/L, floor at zero), recomputes uACR and compares fixed predictions. No serum or urine creatinine adjustment.','limitations':'Cross-sectional same-visit measurements, self-reported history, unknown pregnancy retained, age top-coding, complete-outcome selection and assay shifts. Not chronic CKD diagnosis or prospective risk.'},'development':a,'versions':{'python':platform.python_version(),'pandas':pd.__version__,'numpy':np.__version__,'sklearn':sklearn.__version__},'modes':{}}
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
        # Predefined secondary analyses: fixed logistic models, no later-period selection.
        secondary={}
        for label,features,target in [('composite_full_logistic',FEATURES['metabolic'],'outcome'),('composite_without_age_sex',[k for k in FEATURES['metabolic'] if k not in ('age','sex_code')],'outcome'),('albuminuria_only',FEATURES['metabolic'],'albuminuria')]:
            model=candidates(features)['logistic']; x=dev[features]; y0=dev[target]
            p=cross_val_predict(model,x,y0,cv=StratifiedKFold(5,shuffle=True,random_state=SEED),method='predict_proba',n_jobs=1)[:,1]
            t=threshold_for(y0,p,.8); secondary[label]=(model.fit(x,y0),features,target,t,metrics(y0,p,t))
        val,b=prepare(base,extended,kidney,'validation'); r['later_period']=b
        if set(dev.SEQN)&set(val.SEQN): raise ValueError('Overlapping IDs')
        r['secondary']={}
        for label,(model,features,target,t,dev_metrics) in secondary.items():
            r['secondary'][label]={'features':features,'target':target,'development_oof':dev_metrics,'later_period':metrics(val[target],model.predict_proba(val[features])[:,1],t),'threshold':t}
        yy=val.outcome; r['constant_baseline']=metrics(yy,np.full(len(val),y.mean()),.5)
        for mode,bundle in trained.items():
            p=bundle['model'].predict_proba(val[bundle['features']])[:,1]; t=bundle['threshold']; m=r['modes'][mode]
            m['later_period']=metrics(yy,p,t); m['calibration']=calibration(yy,p); m['ci_iid']=intervals(yy,p,t); m['subgroups']={}
            for field in ['age_group','sex_code','race_code']:
                for group in val[field].dropna().unique():
                    mask=val[field].eq(group).to_numpy(); sub=yy[mask]; m['subgroups'][f'{field}={group}']=metrics(sub,p[mask],t) if len(sub)>=50 and sub.sum()>=10 and (1-sub).sum()>=10 else {'n':len(sub),'positives':int(sub.sum()),'suppressed':'Sparse subgroup'}
            mask=val.bridge_outcome.notna().to_numpy(); m['assay_bridge_sensitivity']=metrics(val.bridge_outcome[mask].astype(int),p[mask],t)
            path=output/f'{mode}_model.joblib'; joblib.dump(bundle,path); m['artifact_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
            print(mode,m['later_period'],flush=True)
    (output/'results.json').write_text(json.dumps(r,indent=2,allow_nan=False),encoding='utf-8'); write_report(r,output/'report.html'); print('RENAL RESEARCH COMPLETE',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--base',type=Path,default=ROOT/'ml/datasets/nhanes.zip'); p.add_argument('--extended',type=Path,default=ROOT/'ml/datasets/nhanes_extended.zip'); p.add_argument('--kidney',type=Path,default=ROOT/'ml/datasets/nhanes_kidney.zip'); p.add_argument('--output',type=Path,default=OUT); a=p.parse_args(); run(a.base,a.extended,a.kidney,a.output)
