# Update 13 — Cardiovascular Intelligence

This is an additive research-only Python module. It does not change FastAPI, Angular, PostgreSQL, or existing model files. Updates 03, 04, and 11 must remain installed: their source modules supply data loading, preprocessing, candidate estimators, metrics, explanations, and BP aggregation. The ML environment used for Update 12 is sufficient. Reference results were produced with Python 3.13.5, pandas 2.2.3, NumPy 2.3.5, scikit-learn 1.8.0. Local results may differ slightly.

## Installation (Windows PowerShell)

1. Back up the project. Merge the extracted update contents into MedPredict-X, preserving earlier modules.
2. Put the original `nhanes_cardiovascular.zip` into `ml/datasets/` next to `nhanes.zip` and `nhanes_extended.zip`. Do not unzip the data archives.
3. From the project root, run:

```powershell
.\ml\.venv\Scripts\python.exe -m unittest ml.cardiovascular_v1.test_research -v
.\ml\.venv\Scripts\python.exe -m ml.cardiovascular_v1.train
.\ml\.venv\Scripts\python.exe -m ml.cardiovascular_v1.explain --mode metabolic
start ml/cardiovascular_v1/outputs/report.html
Get-ChildItem ml/cardiovascular_v1/outputs
```

Expect 4 tests and `OK`, followed by `CARDIOVASCULAR RESEARCH COMPLETE` for training. The explanation can take longer than the basic mode because it evaluates 4096 subsets. Use only locally trained trusted joblib files; the ZIP does not ship fitted artifacts. Reference report and JSON are in `reference_results/`, distinct from locally generated `outputs/`.

## Protocol

Composite of reported clinician-diagnosed heart failure, coronary heart disease, angina, heart attack, and stroke (MCQ160B–F). Any explicit yes gives positive; five explicit no responses give negative; other patterns are unknown and excluded. Cohort: adults 20+, complete basic predictors, positive exam weights, known pregnancy excluded. Missing additional predictors are imputed within training folds. Basic (4), lifestyle (7), metabolic (12) features. No history items, identifiers or outcome used as predictors. Train on 2017–March 2020, select by development-only 5-fold out-of-fold Brier score, and select the primary threshold for at least 80% development OOF sensitivity. Compare logistic regression, random forest, histogram gradient boosting and sigmoid-calibrated logistic regression. Evaluate fixed models on 2021–2023; these survey cycles have been used in earlier project experiments. Unweighted exploratory metrics and IID conditional bootstrap intervals are not survey-design-adjusted. Reference development N=7919, positive=949; later N=5683, positive=702. Cohorts across different research domains may overlap.

Current measurements can be consequences of prior disease and treatment. Reported history is not adjudicated incident disease, current diagnosis or prospective risk. The composite is heterogeneous and susceptible to survivor and recall biases. No clinical or Sri Lankan population validation; no medical decisions, screening or treatment advice. Use fictional examples only. See report and results.json for provenance, calibration, subgroup metrics and model hashes.

## Official questionnaire codebooks
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_MCQ.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/MCQ_L.htm
