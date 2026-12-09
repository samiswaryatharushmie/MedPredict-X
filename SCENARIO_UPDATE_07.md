# MedPredict X — Update 07: scenario laboratory

Requires Updates 01, 03, 04, 05, 06, both existing virtual environments, and locally trained NHANES v2 models. Back up your project before merging. Stop the FastAPI and Angular servers. Merge the ZIP contents into the **MedPredict-X** root, allowing replacements of the listed files. If you customized any of these files, merge those edits instead of blindly overwriting them.

No database migration, new dependencies, or retraining is required. No model artifacts, datasets, credentials, virtual environments or database records are shipped.

## Start and test (PowerShell)
From the project root in terminal 1:

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload
```

From the project root in terminal 2:

```powershell
cd frontend-x
npm run build
npm start -- --host 127.0.0.1 --port 4200
```

If a new terminal starts in a different folder, navigate to the project root first. Do not run `cd backend` if already in backend. Do not start a second server on an occupied port.

Open http://127.0.0.1:4200, sign in with your existing administrator credentials, open Research laboratory, run a fictional Basic assessment. Below its explanation find **Explore a hypothetical scenario**. Select BMI, enter a different fictional value (e.g. 30 if the original is 29), check the fictional-data confirmation, and click Compare scenario. Compare both outputs and their signed difference in percentage points. Try a Metabolic run too. The original assessment remains saved; the scenario itself does not create a history entry or alter patient records. Both probabilities are recomputed using the same current artifact, so if you retrained after saving the original run its old output may differ. The current artifact hash is available in Scenario provenance. The duration is server computation including subprocess startup, not full browser latency.

The new endpoint `POST /research/scenarios` requires an admin bearer session. It accepts a baseline ResearchRequest, the name of a numeric feature and one alternative value. The alternative must differ, be within the training-data range, and satisfy the paired blood-pressure/cholesterol rules. Age and categorical variables cannot be changed in this simulator. The comparisons do not compute Shapley explanations: those remain available through the existing research runs endpoint.

Optional integration test (run separately from other test modules, in backend, with its virtual environment active; uses a temporary SQLite database and your trained artifacts, not your local PostgreSQL data):

```powershell
python -m unittest discover -s tests -p "test_scenario_api.py"
```

If the test environment lacks httpx, install it with `python -m pip install httpx` in the backend environment. No need to install it merely to use the scenario UI.

## Verification and scope
Python compilation, integration test with synthetic fitted model artifacts (all three modes, unauthorized and patient-role rejection, range/confirmation/immutable/no-op checks, probability agreement with existing explanation path, no new history row), strict TypeScript source check using minimal Angular declarations, and existing mocked API-client test passed in the preparation environment. Full Angular template compilation, local NHANES artifact testing and live PostgreSQL/browser checks are not verified here.

Model scores remain experimental: not diagnosis, future risk, causal effects, or advice. The comparison intentionally uses no medical thresholds or recommended changes. Full performance optimization (including persistent workers), advanced analytics, additional role portals, the evidence assistant, and major UI redesign are deferred. Existing model startup and exact explanation behavior are unchanged. The new comparison computes two probabilities in a single model load, without exact explanations, and shows measured server duration. It is not a benchmark proving the original engine is faster. No new clinical validation is claimed.
