# MedPredict X — Research Update 04

## Install on Windows
This is an additive research update, not a backend replacement. Keep `ml/nhanes_v1` (Update 03), the existing `ml/.venv` and both original ZIPs. Extract the update into the project root; copy `nhanes_extended.zip` to `ml/datasets/nhanes_extended.zip` beside `nhanes.zip`. The ZIPs may contain nested folders or files in one folder. No extraction of the datasets is needed.

Run from the MedPredict-X root in PowerShell:

```powershell
.\ml\.venv\Scripts\python.exe -m unittest ml.nhanes_v2.test_research
.\ml\.venv\Scripts\python.exe -m ml.nhanes_v2.train
.\ml\.venv\Scripts\python.exe -m ml.nhanes_v2.explain --mode metabolic
start ml/nhanes_v2/outputs/report.html
```

If the ML environment is absent, create it with `python -m venv ml/.venv`, then install with `.\ml\.venv\Scripts\python.exe -m pip install -r ml/nhanes_v2/requirements.txt`. The four tests use both uploaded dataset ZIPs. The training output contains three local model bundles, aggregate JSON and a report. Do not load untrusted joblib files. The supplied reference results contain aggregate statistics and a fictional explanation, not the dataset or model bundles. Keep generated models and dataset archives out of Git unless reviewed for distribution and provenance. No database changes.

## Research design
Outcome: a single measured HbA1c >= 6.5% in the Update 03 analytical cohort (adults aged >=20 with no reported diabetes, including borderline responses, excluding reported current insulin/pills and known pregnancy; missing medication and pregnancy status were retained). This is not confirmed disease or future disease onset. All models use the same pre-existing complete basic/BP cohort. Additional missing values are imputed within each fold (median numeric, mode categorical); this does not resolve possible nonresponse bias. Age and sex are survey variables, age is topcoded at 80. Recorded survey sex is not gender identity. The labels, identifiers, survey weights and outcome-defining lab measurement are not model inputs. Selection uses minimum pooled development out-of-fold Brier score, with inner calibration; the same folds are used across feature sets. Selection and threshold tuning on OOF estimates can introduce optimism. We evaluate thresholds with development sensitivity targets of 80% and 90%, not clinical recommendations. The newer period was previously inspected, so all results there are exploratory; a new untouched evaluation cohort is needed. There is no prospective or clinical validation, and no Sri Lankan validation. Primary analysis is unweighted; supplementary weighted metrics use the cycle-specific base HbA1c weights. Bootstrap intervals are IID and not complex-survey-design-adjusted. Sparse subgroup estimates are suppressed. The constant baseline is the development event fraction. False positives are negative participants below the measured HbA1c threshold, not confirmed disease-free people. 

## Feature dictionary
| Feature | Source and meaning |
|---|---|
| age, sex_code, bmi, waist_cm | Update 03 demographics and body measurements |
| smoking_code | SMQ020 and SMQ040: 0 fewer than 100 lifetime cigarettes, 1 former established smoker, 2 current established smoker; other responses missing. Not all tobacco use. |
| sitting_minutes | PAD680 usual minutes sitting per day; 7777/9999 and invalid values missing. Exercise questions are not harmonized across cycles. |
| sleep_hours | (5*SLD012 + 2*SLD013)/7; require both valid reported sleep durations (2–14 h, survey bounds). |
| systolic, diastolic | Update 03 mean of available valid paired BP readings, mmHg |
| total_cholesterol | LBXTC, mg/dL; nonpositive or missing values excluded from observed values |
| hdl_cholesterol | LBDHDD, mg/dL; nonpositive or missing values excluded from observed values |

Exact interventional Shapley values are calculated on the probability scale with a fixed 32-complete-row development background. They describe the fitted model, not causal effects or clinical advice. The background may contain correlated features, so hybrid feature combinations are not necessarily realistic. Reference models were trained using the versions recorded in results.json; your local numeric results can vary by software version. No class rebalancing is performed; threshold selection explicitly investigates the sensitivity/specificity tradeoff.

## Official data documentation
- 2017–March 2020: https://wwwn.cdc.gov/nchs/nhanes/search/DataPage.aspx?Cycle=2017-2020
- 2021–2023: https://wwwn.cdc.gov/nchs/nhanes/search/DataPage.aspx?Cycle=2021-2023
- Physical activity: https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_PAQ.htm and https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/PAQ_L.htm
- Smoking: https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_SMQ.htm and https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SMQ_L.htm
- Sleep: https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_SLQ.htm and https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SLQ_L.htm
- Cholesterol: https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/TCHOL_L.htm and https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/HDL_L.htm

## Next steps
Freeze the exploratory benchmark, document the limitations, and define a separate independent evaluation protocol before additional model tuning. Integrate only as a clearly labelled research demonstration with fictional data and no clinical decisions. For an independent cohort, verify comparability and access before downloading more data.
