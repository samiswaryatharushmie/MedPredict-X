import argparse,json
import joblib
from ml.nhanes_v1.explain import explain as exact_explain
from .data import FEATURES,OUT

def explain(bundle,values):
    if 'smoking_code' in values and values['smoking_code'] not in (0,1,2): raise ValueError('smoking_code must be 0, 1 or 2')
    return exact_explain(bundle,values)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--mode',choices=FEATURES,default='metabolic'); a=p.parse_args()
    b=joblib.load(OUT/f'{a.mode}_model.joblib') # trusted locally trained models only
    v={'age':50,'sex_code':2,'bmi':30,'waist_cm':100,'smoking_code':0,'sitting_minutes':300,'sleep_hours':7.5,'systolic':130,'diastolic':80,'total_cholesterol':180,'hdl_cholesterol':50}
    print(json.dumps(explain(b,{k:v[k] for k in b['features']}),indent=2))
