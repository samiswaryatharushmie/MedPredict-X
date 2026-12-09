"""Fictional explanation demo using trusted locally trained artifacts only."""
import argparse,json
import joblib
from threadpoolctl import threadpool_limits
from ml.nhanes_v1.explain import explain
from .data import FEATURES,OUT
EXAMPLE={'age':45,'sex_code':2,'bmi':29,'waist_cm':95,'smoking_code':0,'sitting_minutes':360,'sleep_hours':7,'total_cholesterol':180,'hdl_cholesterol':50,'hba1c':5.5,'systolic':120,'diastolic':75}
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--mode',choices=FEATURES,default='metabolic'); a=p.parse_args()
    b=joblib.load(OUT/f'{a.mode}_model.joblib')
    if b['features']!=FEATURES[a.mode]: raise ValueError('Unexpected model features')
    with threadpool_limits(limits=1):
        print(json.dumps(explain(b,{k:EXAMPLE[k] for k in b['features']}),indent=2))
