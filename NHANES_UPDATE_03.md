# MedPredict X — Research Update 03

Experimental NHANES benchmark, not a medical device or validated screening tool. This update adds `ml/nhanes_v1` only. Do not replace the backend, original migrations, frontend, or previous research experiments. No model artifacts or participant-level data are distributed in this update; train locally using the original ZIP you downloaded from CDC. The included reference results are aggregates from a real run on your uploaded ZIP. Keep the raw ZIP and generated outputs private and do not commit them or credentials to GitHub. The training artifact includes a small set of public-use background feature rows, so do not publish it without review.

## Windows installation

1. Extract the update into your MedPredict-X root (merge `ml`). Copy your original `nhanes.zip` into `ml/datasets/nhanes.zip` (create the datasets folder if missing). No need to extract the raw data ZIP; the loader detects the files anywhere inside it. It can also accept an extracted directory with `--source path`.
2. Open a terminal in the MedPredict-X root. If currently inside backend, run `cd ..`. To avoid changing your working backend environment, create a separate ML venv and use its Python explicitly:

```powershell
python -m venv ml/.venv
.\ml\.venv\Scripts\python.exe -m pip install -r ml/nhanes_v1/requirements.txt
.\ml\.venv\Scripts\python.exe -m unittest ml.nhanes_v1.test_research
.\ml\.venv\Scripts\python.exe -m ml.nhanes_v1.train
.\ml\.venv\Scripts\python.exe -m ml.nhanes_v1.explain --mode basic
.\ml\.venv\Scripts\python.exe -m ml.nhanes_v1.explain --mode bp
start ml/nhanes_v1/outputs/report.html
```

Expected: four tests (no skips if the ZIP is present), both model modes trained, `NHANES TRAINING AND LATER-PERIOD VALIDATION COMPLETE`. Results may vary slightly by dependency versions. Reference run records the actual environment; dependency bounds above allow newer pandas builds for Windows/Python 3.14. Do not load arbitrary joblib artifacts. Generated models use the local library versions and are not guaranteed portable. If your existing terminal is in the backend, move up to the root before running.

Add these lines to your root `.gitignore` (do not overwrite existing rules):

```
ml/.venv/
ml/datasets/
ml/nhanes_v1/outputs/
```

## Protocol and variables

Development: NHANES 2017–March 2020. Validation: NHANES August 2021–August 2023, held out from model and threshold selection. Merge by SEQN within cycle, requiring one row per identifier per file. Use participants age >=20, self-reported no diabetes or borderline (DIQ010=2 or 3), exclude reported current glucose-lowering pills or insulin (DIQ070/DIQ050=1 where asked), exclude known pregnancy (RIDEXPRG=1), require observed positive HbA1c and positive appropriate survey weight. Missing medication values are retained, often because of questionnaire skips, not interpreted as confirmed absence of medication. Pregnancy status not collected for everyone; unknown retained. Both modes use the same complete-case cohort to compare them fairly; this may select for people with BP measurements even in the basic mode. Age is top-coded at 80. Raw class label: LBXGH >=6.5%. This one laboratory measurement is not a confirmed diagnosis, not necessarily type 2 diabetes, and not an incident disease outcome.

Predictors: RIDAGEYR (age), RIAGENDR (survey sex, 1 male/2 female), BMXBMI (kg/m²), BMXWAIST (cm), plus mean of available positive paired oscillometric systolic/diastolic readings BPXOSY1–3 / BPXODI1–3 (mmHg). No outcome, medication, survey weights, race, participant ID or HbA1c in model inputs. No lifestyle data or additional lab features yet. Race code retained only for exploratory subgroup audit (CDC RIDRETH3 coding). Basic and BP modes are both non-invasive, not two separate lab/non-lab models.

Six candidates per mode: logistic regression, random forest, histogram gradient boosting, each with and without sigmoid calibration. Model selected by lowest mean pooled out-of-fold Brier score, with deterministic tie-breaking; five stratified outer folds and three inner calibration folds. Threshold selected from development OOF predictions for maximum specificity while achieving at least 80% sensitivity; this is an experimental research threshold, not a clinical recommendation. No later-period tuning. Primary metrics unweighted. Supplemental weighted validation metrics use WTPH2YR; earlier-cycle WTMECPRP used in cohort eligibility. No cross-cycle pooling or national prevalence estimates. IID participant bootstrap intervals are conditional on the fixed model, ignore survey clustering/stratification and are NOT valid complex-survey confidence intervals. Subgroups with n<50 or <10 positives/negatives suppressed. Complete-case selection and self-report can bias results; US data cannot establish Sri Lankan performance. A future-risk claim requires separate longitudinal data.

Explainability: exact interventional Shapley values relative to a fixed 32-row training background on the probability scale; not the SHAP package and not causal effects. Input range checks are experimental, not clinical validation. Demonstration uses fictional inputs only.

## Official documentation

- 2017–2020: https://wwwn.cdc.gov/nchs/nhanes/search/DataPage.aspx?Cycle=2017-2020
- 2021–2023: https://wwwn.cdc.gov/nchs/nhanes/search/DataPage.aspx?Cycle=2021-2023
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_DEMO.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_DIQ.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_GHB.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_BPXO.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DIQ_L.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/GHB_L.htm (phlebotomy weights)
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/BPXO_L.htm
- https://www.niddk.nih.gov/health-information/diagnostic-tests/a1c-test

## Reference findings and next steps

See `ml/nhanes_v1/reference_results/report.html` and `results.json` for the actual validation. Basic model detects 108/118 elevated HbA1c cases but flags 2,356/4,428 negative cases. Precision is only 4.38%, and both models have low specificity. These are important limitations, not a success claim. Additional harmonized predictors (family history, physical activity, smoking, medications, lipids), missing-data sensitivity analyses, complex-survey statistical methods, and independent local validation should be considered before any practical screening claims. Because the 2021–2023 results have now been inspected, subsequent model changes based on those results need another untouched validation cohort or must be labeled exploratory. No backend integration is included in this update.
