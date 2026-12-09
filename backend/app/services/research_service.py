"""Run the ML environment separately from FastAPI. Local research only."""
import json
import os
from pathlib import Path
import subprocess
from threading import BoundedSemaphore
from time import perf_counter
from fastapi import HTTPException
from app.schemas.research import DOMAIN_INFO, ResearchRequest, ResearchResult, ScenarioRequest, ScenarioResponse

ROOT = Path(__file__).resolve().parents[3]
ML_PYTHON = ROOT / 'ml' / '.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
MODULES = {'glycemic':'nhanes_v2','hypertension':'hypertension_v1','renal':'renal_v1','cardiovascular':'cardiovascular_v1'}
SLOT = BoundedSemaphore(1)


def _invoke(mode: str, module: str, request: dict) -> dict:
    domain = request.get('domain', 'glycemic')
    out = ROOT / 'ml' / MODULES[domain] / 'outputs'
    if not ML_PYTHON.is_file() or not (out / f'{mode}_model.joblib').is_file() or not (out / 'results.json').is_file():
        raise HTTPException(503, 'Train the selected domain in the local ML environment first')
    if not SLOT.acquire(blocking=False):
        raise HTTPException(503, 'Research engine is busy; try again shortly')
    try:
        env = {k: v for k, v in os.environ.items() if k.upper() in {'PATH','SYSTEMROOT','WINDIR','TEMP','TMP','HOME','USERPROFILE','LOCALAPPDATA','APPDATA','SYSTEMDRIVE','COMSPEC','LD_LIBRARY_PATH'}}
        env.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', PYTHONUTF8='1')
        completed = subprocess.run([str(ML_PYTHON), '-m', module], cwd=ROOT, env=env,
            input=json.dumps(request, allow_nan=False),
            capture_output=True, text=True, encoding='utf-8', timeout=120, check=True)
        payload = json.loads(completed.stdout)
        if payload.get('error') == 'invalid_features':
            raise HTTPException(422, 'Features outside supported development ranges or invalid categories')
        if 'result' not in payload:
            raise HTTPException(503, 'Model unavailable or version mismatch; retrain the selected domain')
        return payload['result']
    except (OSError, subprocess.SubprocessError, ValueError, TypeError) as exc:
        raise HTTPException(503, 'Research engine failed; verify the ML environment and trained artifacts') from None
    finally:
        SLOT.release()


def run_research(data: ResearchRequest) -> ResearchResult:
    payload = _invoke(data.mode, 'ml.domain_worker', {'domain': data.domain, 'operation':'explain', 'mode': data.mode, 'features': data.features})
    try:
        result = ResearchResult.model_validate(payload)
        if set(result.contributions) != set(data.features) or abs(result.probability-result.baseline_probability-sum(result.contributions.values())) > 1e-8:
            raise ValueError('Invalid explanation')
        return result
    except (ValueError, TypeError):
        raise HTTPException(503, 'Invalid model response') from None


def run_scenario(data: ScenarioRequest) -> ScenarioResponse:
    start = perf_counter()
    base = data.baseline
    payload = _invoke(base.mode, 'ml.domain_worker', {'domain': base.domain, 'operation':'scenario', 'mode': base.mode, 'baseline': base.features, 'alternative': data.alternative().features})
    try:
        result = ScenarioResponse.model_validate({**payload, 'domain': base.domain, 'mode': base.mode, 'feature': data.feature,
            'baseline_value': base.features[data.feature], 'alternative_value': data.alternative_value,
            'elapsed_ms': (perf_counter()-start)*1000,
            'warning': 'Fictional model sensitivity experiment only. Changes are not causal effects, health improvements, or treatment recommendations.'})
        if abs(result.delta - (result.alternative_probability-result.baseline_probability)) > 1e-10:
            raise ValueError('Invalid delta')
        return result
    except (ValueError, TypeError):
        raise HTTPException(503, 'Invalid scenario response') from None


def analytics(domain):
    """Only aggregate local evaluation metrics; no participant data or arbitrary paths."""
    path = ROOT / 'ml' / MODULES[domain] / 'outputs' / 'results.json'
    try:
        raw = json.loads(path.read_text(encoding='utf-8'))
        modes = {}
        for mode in ('basic','lifestyle','metabolic'):
            m = raw['modes'][mode]
            model_path = path.parent / f'{mode}_model.joblib'
            if not model_path.is_file():
                raise ValueError('Missing model')
            import hashlib
            digest = hashlib.sha256(model_path.read_bytes()).hexdigest()
            if m.get('artifact_sha256') and m['artifact_sha256'] != digest:
                raise ValueError('Artifact mismatch')
            modes[mode] = {'selected':m['selected'], 'threshold':m['threshold'] if 'threshold' in m else m['thresholds']['80'],
                'metric':m['later_period'], 'calibration':m.get('calibration',m.get('later_period_calibration')),
                'subgroups':m['subgroups'], 'ci':m.get('ci_iid',m.get('later_period_ci_iid')),
                'candidates':m['candidates'], 'artifact_sha256':digest}
        result = {'domain':domain,'title':DOMAIN_INFO[domain][0], 'target':DOMAIN_INFO[domain][1],
            'protocol':raw['protocol'], 'modes':modes, 'versions':raw['versions']}
        # Fail closed on malformed or nonfinite data.
        json.dumps(result, allow_nan=False)
        return result
    except (OSError,ValueError,KeyError,TypeError):
        raise HTTPException(503, 'Local evaluation artifacts missing or inconsistent; retrain the selected domain') from None
