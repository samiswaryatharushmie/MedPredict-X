# MedPredict X — Update 05: research API and experiment history

Local fictional-data research demonstration only. This is not clinical screening, diagnosis, future risk prediction, or medical advice. The NHANES 2021–2023 results were already examined, so Update 04's later-period comparison is exploratory. The metabolic model's precision was about 5%, with no independent confirmation or Sri Lankan validation. Do not enter actual patient measurements or link experimental results to clinical decisions.

## Install (Windows PowerShell)

1. Stop Uvicorn (Ctrl+C). Back up the original project and PostgreSQL. Copy the contents of this ZIP into the project root, merging folders and replacing only the included files. The changes to `backend/app/main.py` and `backend/migrations/env.py` add the new router and model to Update 01's versions. If you have customized either file, merge the added imports and `include_router` call instead of discarding those changes.
2. Retain `backend/.env`, `backend/venv`, `ml/.venv`, both NHANES ZIPs, `ml/nhanes_v1`, `ml/nhanes_v2` and the trained outputs from Update 04. This patch does not include model binaries or datasets and does not retrain models. Only load artifacts produced locally by the trusted training code; joblib deserialization can execute code. Do not publish artifacts that include training background records without reviewing the data-use rules.
3. From the project root:

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m alembic current
python -m alembic heads
```

Current revision should be `9a4e61b23c10` (or `b7c1e56a209d` if already applied), with a single head `b7c1e56a209d`. Stop if unexpected.

```powershell
python -m alembic upgrade head
python -m alembic current
python -m uvicorn app.main:app --reload
```

Expected current: `b7c1e56a209d (head)`. No new admin account or dependency installation is required if both environments were already working. Keep the server on localhost.

4. Open a second VS Code terminal in `backend` with the backend venv active and run:

```powershell
python -m app.check_research
```

Confirm `y`, enter your existing administrator username and private password. The utility creates one fictional research run, retrieves it, checks explanation additivity, logs out and confirms access is denied afterward. It does not print credentials or tokens. Each successful run is retained in the new history table.

5. Optional: in Swagger (`http://127.0.0.1:8000/docs`), the Experimental research section exposes `GET /research/models`, `POST /research/runs`, `GET /research/runs`, `GET /research/runs/{run_id}`. All require an admin session; runs are scoped to the authenticated administrator. No patient IDs are stored. The POST requires exactly the feature names for the chosen mode and `fictional_data: true`. Use only fictional data; this confirmation is not a guarantee that users never enter real data.

## Architecture and behavior

FastAPI launches the separate ML Python interpreter for each run, with JSON via stdin/stdout, a 120-second timeout, and a one-at-a-time per-process lock. It uses local artifacts from `ml/nhanes_v2/outputs`, checks the recorded Python/Pandas/NumPy/scikit-learn versions, validates the input and stores the features, probability, baseline, Shapley values, model name, environment versions and artifact SHA-256. This hash identifies the loaded local artifact, not a security signature. Retrain only if artifacts are missing or version mismatch is reported; do not replace them with downloads from unknown sources. Do not retrain while running the API.

This is a local single-server architecture, not a production inference service. Input ranges are training bounds, not guarantees of clinical plausibility or applicability. The user must supply complete fictional features for the selected mode, even though training supports missing values. The experiment cohort is selected adults aged 20+ without reported diabetes (including borderline). No clinical recommendation or diagnosis is produced.

## Tests

The new integration test passed using temporary SQLite and the actual Update 04 trained artifacts, all three modes, model metadata, explanation additivity, invalid requests, admin-only access and per-admin isolation. The existing backend integration test also passed separately. Alembic metadata consistency and PostgreSQL dialect DDL compilation passed; actual Windows PostgreSQL and Windows subprocess behavior require your local smoke test. The test files should be run separately because the original tests initialize their own temporary database environment at import time.

```powershell
# Optional isolated automated test, from backend (requires existing test dependencies):
python -m unittest discover -s tests -p test_research_api.py
```

Never run the public demo with real medical information. Before publishing, check .gitignore, legacy scripts, datasets, local model artifacts, credentials and the research limitations.
