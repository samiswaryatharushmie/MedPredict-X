"""Versioned, deterministic educational FAQ retrieval. No generative model or patient data."""
import re

VERSION = 'knowledge-v1.1'
REVIEWED = '2026-12-05'
SOURCES = {
    'a1c': ('NIDDK — The A1C Test & Diabetes', 'https://www.niddk.nih.gov/health-information/diagnostic-tests/a1c-test'),
    'prevention': ('CDC — Preventing Type 2 Diabetes', 'https://www.cdc.gov/diabetes/prevention-type-2/index.html'),
    'nhanes': ('CDC/NCHS — NHANES public data', 'https://wwwn.cdc.gov/nchs/nhanes/Default.aspx'),
    'survey': ('CDC/NCHS — 2021–2023 survey design', 'https://wwwn.cdc.gov/Nchs/Nhanes/continuousnhanes/overviewbrief.aspx?cycle=2021-2023'),
    'metrics': ('scikit-learn — Metrics and scoring', 'https://scikit-learn.org/stable/modules/model_evaluation.html'),
    'calibration': ('scikit-learn — Probability calibration', 'https://scikit-learn.org/stable/modules/calibration.html'),
    'shap': ('SHAP documentation — Causal interpretation cautions', 'https://shap.readthedocs.io/en/latest/example_notebooks/overviews/Be%20careful%20when%20interpreting%20predictive%20models%20in%20search%20of%20causal%20insights.html'),
}
# Original summaries of linked sources; project-specific statements from the Update 04/08 protocol.
TOPICS = [
    ('hba1c','Health education','What is HbA1c?', ['hba1c','a1c','glycated hemoglobin','what is a1c','what does hba1c mean','explain hba1c'], 'HbA1c is a blood test reflecting average glucose over roughly the preceding three months. It is used in diabetes testing and monitoring. Some blood conditions can affect its reliability. A result suggesting diabetes usually needs confirmation when clear symptoms are absent. A clinician should interpret an individual result.', ['a1c']),
    ('prevention','Health education','What is type 2 diabetes prevention?', ['diabetes prevention','preventing type 2 diabetes','how to prevent type 2 diabetes','what is diabetes prevention'], 'Population-level evidence supports healthy eating, regular physical activity and structured lifestyle programs in reducing or delaying type 2 diabetes among people at increased risk. This is general education, not a personalized plan or an estimate of benefit from MedPredict X.', ['prevention']),
    ('nhanes','Research','What is NHANES?', ['nhanes','explain nhanes','what is the nhanes dataset','nhanes dataset'], 'NHANES combines interviews, physical examinations and laboratory measurements in a US population survey. Its sampling design and weights matter for population inference. MedPredict X uses 2017–March 2020 for development and 2021–2023 for exploratory later-period evaluation. These are separate cross-sectional survey periods, not a longitudinal follow-up of the same participants.', ['nhanes','survey']),
    ('target','Research','What does MedPredict X predict?', ['model output','prediction target','what does the model predict','what is the model output','future risk','is this a diagnosis'], 'MedPredict X contains four separate cross-sectional research outcomes in selected adults aged 20 or older: elevated measured HbA1c, elevated measured blood pressure, abnormal single-visit kidney markers, and reported cardiovascular disease history. The glycemic, blood pressure and renal cohorts exclude the relevant reported condition as specified in their research protocols. The outcomes and eligible cohorts differ; their probabilities cannot be combined into a health score. None predicts future disease onset or establishes a diagnosis. Inputs are fictional and the models lack clinical and Sri Lankan validation.', ['a1c','nhanes']),
    ('precision','Model evaluation','What is precision?', ['precision','positive predictive value','explain precision','why is precision low'], 'Precision is the fraction of predicted positive observations that are actually positive in an evaluation dataset. It depends on the outcome prevalence and chosen threshold. Low precision means many positive flags are false positives, limiting practical usefulness even when sensitivity is high.', ['metrics']),
    ('sensitivity','Model evaluation','What is sensitivity?', ['sensitivity','recall','true positive rate','what is recall','explain sensitivity'], 'Sensitivity (recall) is the fraction of observed positive cases that are classified positive. Higher sensitivity means fewer missed positives, but depending on the threshold it can come with more false positives.', ['metrics']),
    ('specificity','Model evaluation','What is specificity?', ['specificity','true negative rate','explain specificity'], 'Specificity is the fraction of observed negative cases classified negative. It equals one minus the false-positive rate. Sensitivity and specificity should be considered together when comparing thresholds.', ['metrics']),
    ('roc','Model evaluation','What is ROC-AUC?', ['roc auc','roc','auc','roc curve','what is auc','explain roc auc'], 'The ROC curve compares the true-positive and false-positive rates across thresholds. ROC-AUC measures ranking discrimination across thresholds; it is not classification accuracy or proof of clinical utility.', ['metrics']),
    ('pr','Model evaluation','What is a precision-recall curve?', ['precision recall curve','pr curve','average precision','what is average precision'], 'A precision-recall curve shows the trade-off between finding positive cases and the fraction of positive predictions that are correct. Average precision summarizes this trade-off across thresholds. These measures are useful when the positive class is rare.', ['metrics']),
    ('calibration','Model evaluation','What is probability calibration?', ['calibration','probability calibration','calibration curve','explain calibration'], 'Calibration compares predicted probabilities with observed outcome frequencies among groups of similar predictions. Good calibration on one dataset does not guarantee calibration in another population. Small bins produce uncertain frequency estimates.', ['calibration']),
    ('brier','Model evaluation','What is the Brier score?', ['brier score','brier','explain brier score'], 'For a binary outcome, the Brier score averages the squared difference between predicted probabilities and observed labels. Lower is better on the same evaluation data. It reflects several properties of probability forecasts, not calibration alone.', ['metrics']),
    ('shap','Explainable AI','What are Shapley explanations?', ['shap','shapley','shapley values','explainable ai','what is shap','feature contributions','what are shap values'], 'Shapley-based explanations allocate the difference between a model output and a reference baseline among input features. Our engine uses exact interventional Shapley calculations. Contributions describe model behavior under its explanation assumptions; they are not causal effects or treatment recommendations.', ['shap']),
    ('scenario','Explainable AI','How does the scenario simulator work?', ['scenario simulator','what if simulator','what if','how does the scenario work'], 'The simulator recomputes outputs for two fictional input sets with the same current model artifact. One input changes while the others stay fixed. The difference measures model sensitivity, not the effect of a real intervention. Scenarios are not saved to patient records or research history.', ['shap']),
]

def normalize(text: str) -> str:
    return ' '.join(re.findall(r'[a-z0-9]+', text.lower()))

INDEX = {normalize(q): item for item in TOPICS for q in [item[2], *item[3]]}

def catalog():
    return [{'id': t[0], 'category': t[1], 'question': t[2]} for t in TOPICS]

def retrieve(question: str):
    key = normalize(question)
    # Strict full-question matching intentionally avoids guessing at medical intent.
    topic = INDEX.get(key)
    if topic is None:
        return {'status': 'unsupported', 'title': 'Outside the current knowledge library',
                'answer': 'I can only retrieve the listed general education and research topics. I cannot interpret personal symptoms, test values, medication questions or emergencies. For individual medical concerns contact a qualified healthcare professional; for urgent or severe symptoms seek local emergency help.',
                'sources': [], 'version': VERSION}
    return {'status': 'matched', 'title': topic[2], 'answer': topic[4],
            'sources': [{'title': SOURCES[s][0], 'url': SOURCES[s][1], 'reviewed': REVIEWED} for s in topic[5]], 'version': VERSION}
