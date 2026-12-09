from html import escape
from pathlib import Path

def table(headers,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join(f'<th>{escape(str(c))}</th>' for c in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{escape(str(c))}</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def fmt(x): return '—' if x is None else f'{x:.4f}'
KEYS=['roc_auc','average_precision','brier','sensitivity','specificity','precision']
def write_report(r,path):
    modes=r['modes']; h=['Model','ROC-AUC','AP','Brier','Sensitivity','Specificity','Precision']; body='<h1>MedPredict X / NHANES extended research</h1><p class="warning">Experimental screening research only. Later-period data were previously examined. No clinical use, diagnosis or future-risk claim.</p>'
    body+='<h2>Study protocol</h2><dl>'+''.join(f'<dt>{escape(k)}</dt><dd>{escape(v)}</dd>' for k,v in r['protocol'].items())+'</dl>'
    body+='<h2>Analytical cohorts</h2>'+table(['Period','Participants','Elevated HbA1c','Complete extended features'],[(k,r[k]['positive']+r[k]['negative'],r[k]['positive'],r[k]['complete_extended']) for k in ['development','validation']])+table(['Feature missing','Development','Later period'],[(k,n,r['validation']['extended_missing'][k]) for k,n in r['development']['extended_missing'].items()])
    body+='<h2>Later-period exploratory comparison</h2>'+table(h,[[k,*[fmt(v['later_period'][c]) for c in KEYS]] for k,v in modes.items()]); body+=f"<p>Constant development-prevalence baseline: AP {fmt(r['constant_baseline']['average_precision'])}; Brier {fmt(r['constant_baseline']['brier'])}. Lower Brier is better; higher AP and ROC-AUC are better.</p>"
    for k,v in modes.items():
        body+=f'<h2>{escape(k.title())} assessment</h2><p>Selected model: {escape(v["selected"])}.</p><h3>Development cross-validation (threshold 0.5)</h3>'+table(h,[[x['model'],*[fmt(x[c]) for c in KEYS]] for x in v['candidates']])
        body+='<h3>Threshold trade-offs (development-selected thresholds)</h3>'+table(['Sensitivity target','Threshold','Sensitivity','Specificity','Precision','TN','FP','FN','TP'],[[q,fmt(v['thresholds'][q]),*[fmt(m[c]) for c in ['sensitivity','specificity','precision']],*[int(n) for n in m['confusion']]] for q,m in v['threshold_comparison'].items()])
        body+='<h3>Supplementary evaluation</h3>'+table(h,[[label,*[fmt(v[key][c]) for c in KEYS]] for label,key in [('Survey-weighted descriptive','later_period_weighted'),('Complete extended subset','complete_extended_subset')]])
        body+='<h3>Conditional IID 95% intervals (not survey-design adjusted)</h3>'+table(['Metric','Lower','Upper'],[[name,*[fmt(x) for x in ci]] for name,ci in v['later_period_ci_iid'].items()])
        body+='<h3>Calibration bins</h3>'+table(['N','Mean probability','Observed fraction'],[[x['n'],fmt(x['mean_probability']),fmt(x['observed_fraction'])] for x in v['later_period_calibration']])
        body+='<h3>Subgroups (exploratory, sparse groups suppressed)</h3>'+table(['Group','N','Positive','ROC-AUC','Sensitivity','Precision'],[[g,m['n'],m['positives'],*[fmt(m.get(c)) for c in ['roc_auc','sensitivity','precision']]] for g,m in v['subgroups'].items()])
    body+='<h2>Reproducibility</h2>'+table(['Library','Version'],r['versions'].items())+'<p>Source manifests and SHA-256 checksums are in results.json.</p>'
    Path(path).write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>MedPredict X | NHANES research</title><style>body{max-width:1080px;margin:40px auto;padding:0 20px;font:16px/1.55 system-ui,sans-serif;color:#182b3a;background:#f5f8fa}h1,h2,h3{color:#123d52}h2{border-top:1px solid #cad8df;padding-top:18px}dt{font-weight:bold}dd{margin:0 0 12px}table{border-collapse:collapse;width:100%;background:white}td,th{text-align:left;border-bottom:1px solid #d6e1e6;padding:9px}th{background:#183e52;color:white}.scroll{overflow:auto;margin:10px 0}.warning{border-left:4px solid #9c630b;background:#fff5df;padding:14px}</style>'+body+'</html>',encoding='utf-8')
