"""Two probability evaluations on one trusted local model; no explanations or persistence."""
import json
import sys
import numpy as np
import pandas as pd
from .api_worker import load_bundle


def compare(bundle, baseline, alternative):
    names = bundle['features']
    for row in (baseline, alternative):
        if set(row) != set(names):
            raise ValueError('Invalid features')
        for key in names:
            value = float(row[key]); lo, hi = bundle['ranges'][key]
            if not np.isfinite(value) or not lo <= value <= hi:
                raise ValueError('Outside development range')
        if row['sex_code'] not in (1, 2) or row['age'] != int(row['age']) or row['age'] < 20:
            raise ValueError('Invalid age or sex code')
        if 'smoking_code' in row and row['smoking_code'] not in (0, 1, 2):
            raise ValueError('Invalid smoking code')
        if 'systolic' in row and (row['systolic'] <= row['diastolic'] or row['hdl_cholesterol'] > row['total_cholesterol']):
            raise ValueError('Invalid paired measurements')
    p = bundle['model'].predict_proba(pd.DataFrame([baseline, alternative], columns=names))[:, 1]
    return float(p[0]), float(p[1])


def execute(payload):
    mode = payload['mode']; baseline = payload['baseline']; alternative = payload['alternative']
    bundle, digest, _ = load_bundle(mode)
    a, b = compare(bundle, baseline, alternative)
    return {'baseline_probability': a, 'alternative_probability': b, 'delta': b-a,
            'model': bundle['selected'], 'target': bundle['target'], 'artifact_sha256': digest}


if __name__ == '__main__':
    try:
        print(json.dumps({'result': execute(json.loads(sys.stdin.read(4096)))}, allow_nan=False))
    except ValueError:
        print(json.dumps({'error': 'invalid_features'}))
    except Exception:
        print(json.dumps({'error': 'model_unavailable'}))
