"""Frozen two-cycle experimental benchmark. Run from the project root."""
import argparse, json, platform
from pathlib import Path
import joblib, numpy as np, pandas as pd, sklearn
from sklearn.base import clone
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, confusion_matrix, roc_curve
from .data import prepare, FEATURES, OUT, ROOT
from .report import write_report

SEED=42

def candidates():
    models={'logistic':make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,random_state=SEED)),
            'random_forest':RandomForestClassifier(n_estimators=160,min_samples_leaf=15,max_features='sqrt',random_state=SEED,n_jobs=1),
            'hist_gradient':HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,l2_regularization=2,random_state=SEED)}
    return {**models,**{k+'_sigmoid':CalibratedClassifierCV(clone(v),method='sigmoid',cv=3) for k,v in models.items()}}

def metrics(y,p,t,w=None):
    y=np.asarray(y); p=np.asarray(p); pred=p>=t
    tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1],sample_weight=w).ravel()
    def ratio(a,b): return float(a/b) if b else None
    both=len(np.unique(y))==2
    return {'n':len(y),'positives':int(y.sum()),'roc_auc':float(roc_auc_score(y,p,sample_weight=w)) if both else None,'average_precision':float(average_precision_score(y,p,sample_weight=w)) if both else None,'brier':float(brier_score_loss(y,p,sample_weight=w)),'sensitivity':ratio(tp,tp+fn),'specificity':ratio(tn,tn+fp),'precision':ratio(tp,tp+fp),'npv':ratio(tn,tn+fn),'accuracy':ratio(tp+tn,tp+tn+fp+fn),'observed_fraction':float(np.average(y,weights=w)),'mean_probability':float(np.average(p,weights=w)),'confusion':[float(v) for v in (tn,fp,fn,tp)]}

def threshold_for(y,p,target=.8):
    fpr,tpr,thresholds=roc_curve(y,p,drop_intermediate=False)
    idx=np.flatnonzero((tpr>=target)&np.isfinite(thresholds))
    return float(thresholds[idx[np.argmin(fpr[idx])]])

def calibration(y,p):
    frame=pd.DataFrame({'y':np.asarray(y),'p':p}); frame['bin']=pd.cut(frame.p,np.linspace(0,1,11),include_lowest=True)
    return [{'n':len(g),'mean_probability':float(g.p.mean()),'observed_fraction':float(g.y.mean())} for _,g in frame.groupby('bin',observed=True)]

def intervals(y,p,t):
    # Conditional on fixed model: iid participant bootstrap, NOT complex-survey or model-training uncertainty.
    rng=np.random.default_rng(SEED); y=np.asarray(y); p=np.asarray(p); values=[]
    for _ in range(400):
        i=rng.integers(0,len(y),len(y)); a=y[i]; b=p[i]
        if len(np.unique(a))==2:
            m=metrics(a,b,t); values.append([m['roc_auc'],m['sensitivity'],m['specificity']])
    return {k:[float(x) for x in np.quantile(np.array(values)[:,j],[.025,.975])] for j,k in enumerate(['roc_auc','sensitivity','specificity'])}

def run(source,output):
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    dev,a=prepare(source,'development')
    report={'development':a,'protocol':{'outcome':'One measured HbA1c >= 6.5% among eligible adults without reported diabetes','selection':'Lowest unweighted pooled development OOF Brier score, ties by name','threshold':'Highest specificity with >=80% development OOF sensitivity; experimental only','cv':'5-fold stratified, calibration inner 3-fold','validation':'Later-cycle only; not used for selection or threshold','weighting':'Unweighted training and primary metrics; cycle-specific survey-weighted descriptive sensitivity analysis only','cohort':'Complete shared features; DIQ010 no or borderline; exclude reported current insulin/pills and known pregnancy; missing medication/pregnancy retained','bootstrap':'400 iid participant resamples; not design-based confidence intervals'},'versions':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'sklearn':sklearn.__version__},'modes':{}}
    trained={}
    for mode,features in FEATURES.items():
        x=dev[features]; y=dev.outcome; results=[]; preds={}; models=candidates()
        for name,model in models.items():
            p=cross_val_predict(model,x,y,cv=StratifiedKFold(5,shuffle=True,random_state=SEED),method='predict_proba',n_jobs=1)[:,1]
            preds[name]=p; results.append({'model':name,**metrics(y,p,.5)})
        best=min(results,key=lambda r:(r['brier'],r['model']))['model']; p=preds[best]; t=threshold_for(y,p)
        fitted=models[best].fit(x,y); background=x.sample(n=32,random_state=SEED).reset_index(drop=True)
        trained[mode]={'model':fitted,'features':features,'threshold':t,'background':background,'selected':best,'ranges':{c:[float(x[c].min()),float(x[c].max())] for c in features},'target':report['protocol']['outcome'],'versions':report['versions']}
        report['modes'][mode]={'candidates':results,'selected':best,'threshold':t,'development_oof':metrics(y,p,t),'development_calibration':calibration(y,p)}
        print(f'{mode}: frozen {best}, threshold {t:.5f}',flush=True)
    # No later-cycle values are loaded until both model choices and thresholds are frozen.
    val,b=prepare(source,'validation'); report['validation']=b
    if set(dev.SEQN)&set(val.SEQN): raise ValueError('Overlapping participant IDs across periods')
    for mode,bundle in trained.items():
        p=bundle['model'].predict_proba(val[bundle['features']])[:,1]; y=val.outcome; t=bundle['threshold']; r=report['modes'][mode]
        r['validation']=metrics(y,p,t); r['validation_weighted']=metrics(y,p,t,val.survey_weight); r['validation_ci_iid']=intervals(y,p,t); r['validation_calibration']=calibration(y,p)
        r['subgroups']={}
        for field in ['age_group','sex_code','race_code']:
            for group in val[field].dropna().unique():
                mask=val[field].eq(group).to_numpy(); yy=y[mask]; key=f'{field}={group}'
                r['subgroups'][key]=metrics(yy,p[mask],t) if len(yy)>=50 and yy.sum()>=10 and (1-yy).sum()>=10 else {'n':len(yy),'positives':int(yy.sum()),'suppressed':'Insufficient sample/events for stable metrics'}
        joblib.dump(bundle,output/f'{mode}_model.joblib'); print(f'{mode} validation: {r["validation"]}',flush=True)
    (output/'results.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8'); write_report(report,output/'report.html')
    print('NHANES TRAINING AND LATER-PERIOD VALIDATION COMPLETE',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--source',type=Path,default=ROOT/'ml/datasets/nhanes.zip'); p.add_argument('--output',type=Path,default=OUT); args=p.parse_args(); run(args.source,args.output)
