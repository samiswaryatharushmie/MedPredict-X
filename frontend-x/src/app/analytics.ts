import { Component, computed, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ANALYTICS } from './analytics-data';
import { Mode } from './api';
interface Metric {n:number; positives:number; roc_auc:number|null; average_precision:number|null; brier:number; sensitivity:number|null; specificity:number|null; precision:number|null; confusion:number[]; observed_fraction:number; mean_probability:number; accuracy:number;}
interface Group {n:number;positives:number;suppressed?:string;roc_auc?:number|null;sensitivity?:number|null;specificity?:number|null;precision?:number|null;}
interface Bin {n:number;mean_probability:number;observed_fraction:number;}
interface Engine {selected:string;candidates:(Metric&{model:string})[];thresholds:Record<'80'|'90',number>;later_period:Metric;later_period_weighted:Metric;later_period_ci_iid:Record<string,number[]>;later_period_calibration:Bin[];threshold_comparison:Record<'80'|'90',Metric>;subgroups:Record<string,Group>;curves:null|{roc:number[][];pr:number[][];artifact_sha256:string};}
interface Data {source:string;versions:Record<string,string>;protocol:Record<string,string>;modes:Record<Mode,Engine>;constant_baseline:Metric;}
@Component({selector:'mp-analytics',standalone:true,imports:[CommonModule],templateUrl:'./analytics.html'})
export class Analytics {
 data:Data=ANALYTICS as Data;
 modes:Mode[]=['basic','lifestyle','metabolic']; names:Record<Mode,string>={basic:'Basic',lifestyle:'Lifestyle',metabolic:'Metabolic'};
 mode=signal<Mode>('metabolic'); target=signal<'80'|'90'>('80'); group=signal('age_group');
 engine=computed(()=>this.data.modes[this.mode()]); metric=computed(()=>this.engine().threshold_comparison[this.target()]);
 candidates=computed(()=>this.engine().candidates.slice().sort((a,b)=>a.brier-b.brier));
 groups=computed(()=>Object.entries(this.engine().subgroups).filter(([key])=>key.startsWith(this.group()+'=')).sort(([a],[b])=>a.localeCompare(b)));
 bins=computed(()=>this.engine().later_period_calibration); calMax=computed(()=>Math.min(1,Math.max(.1,Math.ceil(Math.max(...this.bins().flatMap(b=>[b.mean_probability,b.observed_fraction]))*10)/10)));
 matrix=computed(()=>{const [tn,fp,fn,tp]=this.metric().confusion;return [{label:'True negative',n:tn,kind:'correct'},{label:'False positive',n:fp,kind:'incorrect'},{label:'False negative',n:fn,kind:'incorrect'},{label:'True positive',n:tp,kind:'correct'}];});
 setMode(m:Mode){this.mode.set(m);}
 modelName(n:string){return ({logistic:'Logistic regression',logistic_sigmoid:'Calibrated logistic regression',random_forest:'Random forest',random_forest_sigmoid:'Calibrated random forest',hist_gradient:'Histogram gradient boosting',hist_gradient_sigmoid:'Calibrated histogram gradient boosting'} as Record<string,string>)[n]||n;}
 groupLabel(key:string){const [field,v]=key.split('=');return field==='sex_code'?v==='1'?'Male (survey)':v==='2'?'Female (survey)':v:field==='race_code'?'Survey code '+v:v;}
 pct(v:number|null|undefined){return typeof v==='number'&&Number.isFinite(v)?(v*100).toFixed(2)+'%':'—';}
 num(v:number|null|undefined,d=4){return typeof v==='number'&&Number.isFinite(v)?v.toFixed(d):'—';}
 pointX(v:number,max=1){return 48+v/max*300;} pointY(v:number,max=1){return 224-v/max*200;}
 points(a:number[][]){return a.map(([x,y])=>`${this.pointX(x)},${this.pointY(y)}`).join(' ');}
 exportCsv(){const rows=[['Engine','Development sensitivity target','Threshold','TN','FP','FN','TP','ROC-AUC','Average precision','Brier','Sensitivity','Specificity','Precision']];for(const mode of this.modes){const e=this.data.modes[mode];for(const t of ['80','90'] as const){const m=e.threshold_comparison[t];rows.push([mode,t,e.thresholds[t],...m.confusion,m.roc_auc,m.average_precision,m.brier,m.sensitivity,m.specificity,m.precision].map(v=>String(v??'')));}}const url=URL.createObjectURL(new Blob([rows.map(r=>r.join(',')).join('\n')+'\n'],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='medpredict-exploratory-analytics.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
}
