# MedPredict X — Update 11: Blood pressure research

This additive package creates a separate experimental research engine. It does not change the existing diabetes models, backend, database or frontend. The hypertension engine is not yet accessible through the web application; unified multi-condition integration is a later milestone.

## Installation (PowerShell, Windows)

From the MedPredict-X root, merge the extracted ZIP into the project. Keep Updates 03 and 04 installed: their reusable preprocessing, model training and explanation utilities are imported. The existing ML virtual environment is sufficient (pandas, numpy, scikit-learn, joblib, scipy and threadpoolctl).

Place the original `nhanes_hypertension.zip` in `ml/datasets/` next to `nhanes.zip` and `nhanes_extended.zip`. Leave all three archives compressed.

Run from the project root:

```powershell
.\ml\.venv\Scripts\python.exe -m unittest ml.hypertension_v1.test_research -v
.\ml\.venv\Scripts\python.exe -m ml.hypertension_v1.train
.\ml\.venv\Scripts\python.exe -m ml.hypertension_v1.explain --mode metabolic
start ml/hypertension_v1/outputs/report.html
```

Expected: 4 passing tests, `HYPERTENSION RESEARCH COMPLETE`, a JSON explanation and an HTML report. The reference report and results JSON are included in `reference_results/`. Local training writes separate `outputs/` files. Versions may produce small differences. Only load model artifacts you trained locally; joblib deserialization can execute code. Do not publish the generated model bundles without reviewing them: they contain a sample of public-use predictor rows as the explanation background. No raw records or trained models are distributed in this update.

## Research protocol

* Cohort: participants aged 20+ who explicitly report never being told they had high BP (BPQ020=2), excluding known pregnancy and contradictory medication responses. Structural medication skips are not proof of absence of all medications. Unknown pregnancy retained. At least two valid paired oscillometric readings, positive examination weight and complete four basic predictors required. All three feature sets share the same cohort.
* Outcome: arithmetic mean of available valid paired readings (systolic greater than diastolic, diastolic positive); systolic >=130 OR diastolic >=80. This is a measured single-visit outcome, not the full CDC hypertension definition, diagnosis, or prospective risk. Direct blood pressure measurement is preferable for screening.
* Input features: Basic (age, survey sex, BMI, waist); Lifestyle (add smoking category, daily sitting minutes, weighted weekday/weekend sleep); Metabolic (add total cholesterol, HDL, HbA1c). Blood pressure and questionnaire diagnosis/medication variables are excluded from predictors. The HbA1c measurement is a predictor here, not the outcome, unlike the glycemic engine.
* Missing additional inputs imputed within training folds. Compare 12 configurations: three algorithms plus sigmoid-calibrated logistic regression for each of three feature sets. Freeze selections by development OOF Brier score; thresholds chosen for >=80% development OOF sensitivity, not optimized on the later cycle. Development period 2017–March 2020; later-period evaluation August 2021–August 2023. Prior work used these periods for glycemic research, so this is not an untouched external clinical cohort.
* Unweighted primary analysis, no national prevalence estimates, no complex-survey inference. Confidence intervals are conditional IID bootstraps; subgroup estimates exploratory. No Sri Lankan validation. Shapley values use a fixed background and are not causal.

## Source documentation

- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_BPQ.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/BPQ_L.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_BPXO.htm
- https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/BPXO_L.htm
- https://www.cdc.gov/nchs/hus/sources-definitions/hypertension.htm

## Reference verification

Four tests passed against the real source archives; all 12 configurations were evaluated, three models fit and tested on the later period, and the metabolic explanation was computed successfully. This is not clinical validation. Local Windows execution remains to be verified.
