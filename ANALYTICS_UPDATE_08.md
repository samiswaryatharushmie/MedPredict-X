# MedPredict X — Update 08 / Evidence Studio

Requires working Updates 01, 03, 04, 05, 06 and 07. Back up the project, stop Angular before merging, and copy the extracted files into the existing project root. This update changes only the Angular analytics view and adds an optional offline Python exporter. No database migration, backend changes, package installation or retraining is required. Preserve any personal edits when merging.

## Start (Windows PowerShell)

From the MedPredict-X root:

```powershell
cd frontend-x
npm run build
npm start -- --host 127.0.0.1 --port 4200
```

If the backend was stopped, start it in a separate terminal from the project root:

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload
```

Sign in as your existing admin, click Model analytics, then choose an engine and a development sensitivity target (80% or 90%). Confirm counts and metrics change, calibration and ROC/PR curves display, and export metrics downloads a CSV. Confirm Research laboratory still works. The target selector only explores saved operating points, not the deployed model threshold.

## Reference evidence and optional local refresh

Bundled aggregate metrics are copied from Update 04's saved reference report. ROC and PR curve coordinates were reproduced by fitting only the previously selected configurations on the original development cohort, then evaluating on the same later-period cohort. Their metrics and confusion matrices matched the reference results; curve artifact hashes refer to the reproduced artifacts, not your local models. Curves are downsampled to at most 500 points for display, with metrics computed on all participants. The dashboard is static build-time research evidence, not live patient data. No individual NHANES data is included in the new frontend source.

If you want the view to reflect your exact local trained models, stop Angular and run from the project root:

```powershell
.\ml\.venv\Scripts\python.exe -m ml.nhanes_v2.export_analytics
```

This uses your existing `outputs/results.json`, the three locally trained joblib files and both dataset ZIPs. It does not retrain. Only load your own trusted model artifacts. It checks source hashes, scikit-learn version, model metadata and primary metrics before writing aggregate frontend data. If it fails, the bundled reference remains available; do not bypass checks. Rebuild Angular after export. The optional `--reference` switch restores aggregate Update 04 reference metrics without curves.

## Interpretation and limitations

- Later-period 2021–2023 data were previously examined; these are exploratory comparisons, not untouched external validation.
- The outcome is a single measured HbA1c ≥6.5% in a selected cross-sectional cohort, not diagnosis or future onset.
- The 80% and 90% sensitivity targets refer to development OOF predictions; realized later-period sensitivity may differ.
- Calibration and subgroup analyses are descriptive. Sparse subgroups retain the original suppression rule. IID intervals are conditional on fixed models, not complex-survey inference. Survey-weighted AUC is descriptive.
- No clinical or Sri Lankan validation. Low precision remains a serious limitation.
- Exported CSV includes aggregate metrics only; no patient data or credentials.

## Verification

Reference metric consistency and TypeScript strict source checks (minimal Angular type declarations) passed. The offline exporter was exercised against all three refitted selected models and actual NHANES data. Angular template compilation and local browser checks remain required; no Angular dependencies were installed in the build environment.
