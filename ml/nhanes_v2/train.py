"""Development-only model selection; later-period results are exploratory."""
import argparse,json,platform
from pathlib import Path
import joblib,numpy as np,pandas as pd,sklearn
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler,OneHotEncoder
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier,HistGradientBoostingClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import StratifiedKFold,cross_val_predict
from ml.nhanes_v1.train import metrics,threshold_for,calibration,intervals
from .data import prepare,FEATURES,ROOT,OUT
from .report import write_report
SEED=42

def candidates(features):
    cats=[c for c in features if c in ('sex_code','smoking_code')]; nums=[c for c in features if c not in cats]
    pre=ColumnTransformer([('numeric',make_pipeline(SimpleImputer(strategy='median'),StandardScaler()),nums),('category',make_pipeline(SimpleImputer(strategy='most_frequent'),OneHotEncoder(handle_unknown='ignore',sparse_output=False)),cats)])
    raw={'logistic':LogisticRegression(max_iter=1000,random_state=SEED),'random_forest':RandomForestClassifier(n_estimators=80,min_samples_leaf=15,random_state=SEED,n_jobs=1),'hist_gradient':HistGradientBoostingClassifier(max_iter=80,max_leaf_nodes=15,l2_regularization=2,random_state=SEED)}
    models={k:make_pipeline(clone(pre),v) for k,v in raw.items()}
    return {**models,**{k+'_sigmoid':CalibratedClassifierCV(clone(v),method='sigmoid',cv=3) for k,v in models.items()}}

def run(base,extended,output):
    output=Path(output); output.mkdir(parents=True,exist_ok=True); dev,a=prepare(base,extended,'development'); y=dev.outcome
    protocol={'target':'Single HbA1c >=6.5% in selected adults aged 20+ without reported diabetes (includes borderline); not diagnosis or future risk','selection':'Lowest pooled development 5-fold OOF Brier score; calibration inner 3-fold; tie by name','threshold':'Development OOF sensitivity targets 80% (primary) and 90% (secondary); maximize specificity at target','validation':'2021–2023 previously examined in Update 03; exploratory later-period evaluation, NOT untouched validation','cohort':'Frozen Update 03 shared complete basic/BP cohort; additional missing variables retained and imputed within training folds','weighting':'Unweighted primary analysis; supplementary cycle-specific survey-weighted descriptive metrics; no design-based inference','uncertainty':'IID participant bootstrap conditional on fixed models, not complex-survey or training uncertainty','activity':'Only PAD680 sitting time; exercise questionnaire changed across cycles','smoking':'Categorical: fewer than 100 lifetime cigarettes, former established, current established','sleep':'Weighted 5 weekday / 2 weekend hours, reported usual main sleep','limitations':'US cross-sectional survey, rare outcome, cohort selection, survey mode and assay shifts; no Sri Lankan or clinical validation'}
    r={'protocol':protocol,'development':a,'versions':{'python':platform.python_version(),'pandas':pd.__version__,'numpy':np.__version__,'sklearn':sklearn.__version__},'modes':{}}; trained={}
    for mode,features in FEATURES.items():
        x=dev[features]; models=candidates(features); scores=[]; preds={}
        for name,model in models.items():
            p=cross_val_predict(model,x,y,cv=StratifiedKFold(5,shuffle=True,random_state=SEED),method='predict_proba',n_jobs=1)[:,1]; preds[name]=p; scores.append({'model':name,**metrics(y,p,.5)})
        best=min(scores,key=lambda v:(v['brier'],v['model']))['model']; p=preds[best]; thresholds={str(i):threshold_for(y,p,i/100) for i in (80,90)}; fitted=models[best].fit(x,y)
        bundle={'model':fitted,'features':features,'threshold':thresholds['80'],'background':x.dropna().sample(n=32,random_state=SEED).reset_index(drop=True),'selected':best,'ranges':{c:[float(x[c].min()),float(x[c].max())] for c in features},'target':protocol['target'],'versions':r['versions']}; trained[mode]=bundle
        r['modes'][mode]={'selected':best,'candidates':scores,'thresholds':thresholds,'development_oof':metrics(y,p,thresholds['80']),'development_calibration':calibration(y,p)}; print(mode,best,thresholds,flush=True)
    val,b=prepare(base,extended,'validation'); r['validation']=b
    if set(dev.SEQN)&set(val.SEQN): raise ValueError('Overlapping participant IDs')
    r['constant_baseline']=metrics(val.outcome,np.full(len(val),y.mean()),.5)
    for mode,bundle in trained.items():
        features=bundle['features']; yy=val.outcome; p=bundle['model'].predict_proba(val[features])[:,1]; a=r['modes'][mode]; t=bundle['threshold']
        a['later_period']=metrics(yy,p,t); a['later_period_weighted']=metrics(yy,p,t,val.survey_weight); a['later_period_ci_iid']=intervals(yy,p,t); a['later_period_calibration']=calibration(yy,p)
        a['threshold_comparison']={k:metrics(yy,p,v) for k,v in a['thresholds'].items()}; mask=val[FEATURES['metabolic']].notna().all(axis=1); a['complete_extended_subset']=metrics(yy[mask],p[mask],t); a['subgroups']={}
        for field in ['age_group','sex_code','race_code']:
            for group in val[field].dropna().unique():
                mask=val[field].eq(group).to_numpy(); yy0=yy[mask]; a['subgroups'][f'{field}={group}']=metrics(yy0,p[mask],t) if len(yy0)>=50 and yy0.sum()>=10 and (1-yy0).sum()>=10 else {'n':len(yy0),'positives':int(yy0.sum()),'suppressed':'Sparse subgroup'}
        joblib.dump(bundle,output/f'{mode}_model.joblib'); print(mode,a['later_period'],flush=True)
    (output/'results.json').write_text(json.dumps(r,indent=2,allow_nan=False),encoding='utf-8'); write_report(r,output/'report.html'); print('NHANES EXTENDED RESEARCH COMPLETE',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--base',type=Path,default=ROOT/'ml/datasets/nhanes.zip'); p.add_argument('--extended',type=Path,default=ROOT/'ml/datasets/nhanes_extended.zip'); p.add_argument('--output',type=Path,default=OUT); a=p.parse_args(); run(a.base,a.extended,a.output)
