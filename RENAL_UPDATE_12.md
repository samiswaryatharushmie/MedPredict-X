# MedPredict X — Update 12: Renal Intelligence

Research demonstration only. This module classifies single-visit abnormal renal markers, not confirmed chronic kidney disease, future disease risk or treatment need. No backend, frontend, database or existing model changes are included.

## Install on Windows

1. Back up the project; merge this ZIP's contents into the MedPredict-X root. Updates 03, 04 and 11 must already be installed: this module imports their shared data, training and explanation utilities.
2. Copy the original `nhanes_kidney.zip` into `ml/datasets/`. Keep `nhanes.zip` and `nhanes_extended.zip` there. Do not extract the datasets. Filenames inside may be nested in folders; the loader matches filenames case-insensitively.
3. From the project root (PowerShell):

```powershell
cd "$HOME\Desktop\My projects\MedPredict-X"
.\ml\.venv\Scripts\python.exe -m unittest ml.renal_v1.test_research -v
.\ml\.venv\Scripts\python.exe -m ml.renal_v1.train
.\ml\.venv\Scripts\python.exe -m ml.renal_v1.explain --mode metabolic
start ml/renal_v1/outputs/report.html
```

Expected: five tests OK; `RENAL RESEARCH COMPLETE`; fictional explanation JSON with 12 contributions; local HTML report. No new dependency installation or database migration needed with the working previous ML environment. Results can differ across library versions. The reference report records versions and hashes; your local `outputs` is authoritative for your own artifacts. Never load arbitrary untrusted joblib files. No pre-trained binary models or raw data are distributed here.

## Protocol

- Use adults aged 20+ who explicitly report no prior weak/failing kidneys (KIQ022=2), without conflicting dialysis responses, excluding known pregnancy; unknown pregnancy retained. Require positive exam weight, complete basic features and both valid renal markers. No glycemic or BP eligibility exclusion. Cohorts may overlap other disease modules.
- Primary label: single 2021 CKD-EPI creatinine eGFR <60 mL/min/1.73 m² or published uACR >=30 mg/g. This cannot establish chronicity; self-report is not confirmation of no prior disease. Age and recorded survey sex are equation inputs and also model inputs, so the full logistic and age/sex-removed logistic sensitivity experiments use the same composite outcome. A separate albuminuria-only logistic experiment avoids the equation-derived endpoint; its metrics are not directly comparable to the composite target. These three supplementary fits are not selectable engines.
- Three shared-cohort feature sets (4, 7, 12 features); renal lab inputs, identifiers and outcome-defining columns excluded. Mean systolic/diastolic BP from at least two valid paired readings; missing additional features imputed within training folds. Compare 4 configurations per feature set; select by development-only pooled five-fold Brier score; inner three-fold calibration for sigmoid model. Threshold based on 80% development OOF sensitivity, not a clinical recommendation. Later period is exploratory.
- Published uACR is the primary outcome; CDC backward bridge applied to later-period urine albumin for a sensitivity comparison with fixed predictions. Estimated negative albumin truncated to zero; no creatinine adjustment. The supplied files' published uACR agrees with the raw ratio to rounding tolerance. Assay shifts and measurement error remain.
- Unweighted sample-based analysis only; no design-based inference or national prevalence estimate. Later phlebotomy weights not applied. IID bootstrap intervals condition on fitted models, not survey design or training uncertainty. Age top-coding, missing data, selection, self-report and population differences are limitations. No independent clinical or Sri Lankan validation.
- Exact interventional Shapley contributions use a sampled training background, not causal effects. Twelve-feature explanations evaluate 4096 subsets and can be slower than earlier modules. All results are fictional input demonstrations.

## Verification in reference environment

All five data/outcome tests passed, all 12 candidate configurations plus three supplementary logistic analyses completed, all three selected models were fitted and evaluated, and metabolic explanation additivity was verified. Reference Python/pandas/scikit-learn versions are in results.json. Windows execution and web integration remain pending.

## Sources
- https://www.kidney.org/professionals/ckd-epi-creatinine-equation-2021
- https://www.kidney.org/what-criteria-ckd
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_ALB_CR.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/ALB_CR_L.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_BIOPRO.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/BIOPRO_L.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_KIQ_U.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/KIQ_U_L.htm
