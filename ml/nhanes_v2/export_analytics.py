"""Export aggregate local evaluation data; never export individual rows or predictions."""
import argparse, hashlib, json, math
from pathlib import Path
from .data import ROOT, OUT, FEATURES

DEST=ROOT/'frontend-x/src/app/analytics-data.ts'

def compact(report, curves=None, source='Update 04 reference experiment'):
    modes={}
    for mode in FEATURES:
        r=report['modes'][mode]
        modes[mode]={k:r[k] for k in ['selected','candidates','thresholds','later_period','later_period_weighted','later_period_ci_iid','later_period_calibration','threshold_comparison','subgroups']}
        modes[mode]['curves']=None if curves is None else curves[mode]
    return {'source':source,'versions':report['versions'],'protocol':report['protocol'],'modes':modes,'constant_baseline':report['constant_baseline']}

def write(data, dest):
    dest=Path(dest)
    dest.write_text('// Generated aggregate research data. Do not edit manually.\nexport const ANALYTICS = '+json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))+';\n',encoding='utf-8')

def export_local(output=OUT,dest=DEST):
    import joblib, numpy as np, sklearn
    from sklearn.metrics import roc_curve,precision_recall_curve
    from ml.nhanes_v1.train import metrics
    from .data import prepare
    report=json.loads((output/'results.json').read_text(encoding='utf-8'))
    if report['versions']['sklearn']!=sklearn.__version__: raise ValueError('Use the same ML environment used to train Update 04.')
    val,audit=prepare(ROOT/'ml/datasets/nhanes.zip',ROOT/'ml/datasets/nhanes_extended.zip','validation')
    for key in ['files','extended_files']:
        if audit[key]!=report['validation'][key]: raise ValueError('Validation source files do not match the saved evaluation.')
    curves={}
    for mode,features in FEATURES.items():
        path=output/f'{mode}_model.joblib'
        # Only use locally trained, trusted joblib files. Pickle-based formats execute code.
        bundle=joblib.load(path); r=report['modes'][mode]
        if bundle['features']!=features or bundle['selected']!=r['selected'] or not math.isclose(bundle['threshold'],r['thresholds']['80'],abs_tol=1e-12): raise ValueError(f'{mode}: model metadata mismatch')
        y=val.outcome; p=bundle['model'].predict_proba(val[features])[:,1]; m=metrics(y,p,bundle['threshold'])
        expected=r['later_period']
        for key in ['n','positives','roc_auc','average_precision','brier','sensitivity','specificity']:
            if not math.isclose(m[key],expected[key],abs_tol=1e-8): raise ValueError(f'{mode}: metric mismatch: {key}')
        if m['confusion']!=expected['confusion']: raise ValueError(f'{mode}: confusion mismatch')
        fpr,tpr,_=roc_curve(y,p); precision,recall,_=precision_recall_curve(y,p)
        def points(x,z):
            # Keep at most 500 points for rendering. Retain both endpoints.
            ids=np.unique(np.linspace(0,len(x)-1,min(len(x),500),dtype=int))
            return [[round(float(x[i]),6),round(float(z[i]),6)] for i in ids]
        curves[mode]={'roc':points(fpr,tpr),'pr':points(recall,precision),'artifact_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    write(compact(report,curves,'Local Update 04 evaluation / verified aggregate metrics'),dest)
    print('ANALYTICS EXPORT COMPLETE — aggregate results and curve points only')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--reference',action='store_true',help='Restore bundled reference metrics without curves'); args=parser.parse_args()
    if args.reference: write(compact(json.loads((OUT.parent/'reference_results/results.json').read_text(encoding='utf-8'))),DEST); print('REFERENCE ANALYTICS EXPORTED')
    else: export_local()
