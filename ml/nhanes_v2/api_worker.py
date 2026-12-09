"""JSON stdin/stdout bridge for the locally trained research engine."""
import hashlib
import json
import platform
import sys
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import sklearn
from .data import FEATURES, OUT
from .explain import explain


def load_bundle(mode):
    if mode not in FEATURES:
        raise ValueError('Unknown mode')
    path = OUT / f'{mode}_model.joblib'
    versions = {'python': platform.python_version(), 'pandas': pd.__version__, 'numpy': np.__version__, 'sklearn': sklearn.__version__}
    recorded = json.loads((OUT / 'results.json').read_text(encoding='utf-8'))['versions']
    if versions != recorded:
        raise RuntimeError('Retrain models in the current ML environment')
    # Only local artifacts produced by our training module. Joblib is not safe for untrusted files.
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    bundle = joblib.load(path)
    if bundle['versions'] != versions or list(bundle['features']) != list(FEATURES[mode]):
        raise RuntimeError('Model metadata mismatch; retrain locally')
    return bundle, digest, versions

def execute(payload):
    bundle, digest, versions = load_bundle(payload['mode'])
    result = explain(bundle, payload['features'])
    result.update(artifact_sha256=digest, versions=versions)
    return result

if __name__ == '__main__':
    try:
        payload = json.loads(sys.stdin.read(4096))
        result = execute(payload)
        print(json.dumps({'result': result}, allow_nan=False))
    except ValueError:
        print(json.dumps({'error': 'invalid_features'}))
    except Exception:
        print(json.dumps({'error': 'model_unavailable'}))
