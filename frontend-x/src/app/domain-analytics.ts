import {Component, Input, OnChanges, signal, computed} from '@angular/core';
import {CommonModule} from '@angular/common';
import {Api, Domain, Mode} from './api';
interface Metric {n:number; positives:number; roc_auc:number|null; average_precision:number|null; brier:number; sensitivity:number|null; specificity:number|null; precision:number|null; accuracy:number; confusion:number[]; observed_fraction:number; mean_probability:number}
interface Group {n:number;positives:number;suppressed?:string;roc_auc?:number|null;sensitivity?:number|null;specificity?:number|null;precision?:number|null}
interface Bin {n:number;mean_probability:number;observed_fraction:number}
interface Engine {selected:string;threshold:number;metric:Metric;calibration:Bin[];subgroups:Record<string,Group>;ci:Record<string,number[]>;candidates:(Metric&{model:string})[];artifact_sha256:string}
interface Evidence {domain:Domain;title:string;target:string;protocol:Record<string,string>;modes:Record<Mode,Engine>;versions:Record<string,string>}
@Component({selector:'mp-domain-analytics',standalone:true,imports:[CommonModule],templateUrl:'./domain-analytics.html'})
export class DomainAnalytics implements OnChanges {
 @Input({required:true}) api!:Api;
 @Input({required:true}) domain!:Domain;
 data=signal<Evidence|null>(null); error=signal(''); loading=signal(false); mode=signal<Mode>('metabolic');
 modes:Mode[]=['basic','lifestyle','metabolic']; engine=computed(()=>this.data()?.modes[this.mode()]??null);
 private requestId=0;
 ngOnChanges(){void this.load();}
 async load(){const id=++this.requestId;this.data.set(null);this.error.set('');this.loading.set(true);this.mode.set('metabolic');try{const r=await this.api.request<Evidence>('/research/analytics/'+this.domain);if(id===this.requestId)this.data.set(r);}catch(e){if(id===this.requestId)this.error.set(e instanceof Error?e.message:'Evidence unavailable');}finally{if(id===this.requestId)this.loading.set(false);}}
 pct(x:number|null|undefined){return typeof x==='number'?(x*100).toFixed(2)+'%':'—';}
 num(x:number|null|undefined){return typeof x==='number'?x.toFixed(4):'—';}
 entries<T>(o:Record<string,T>){return Object.entries(o);}
 modelName(n:string){return ({logistic:'Logistic regression',logistic_sigmoid:'Calibrated logistic regression',random_forest:'Random forest',random_forest_sigmoid:'Calibrated random forest',hist_gradient:'Histogram gradient boosting',hist_gradient_sigmoid:'Calibrated histogram gradient boosting'} as Record<string,string>)[n]||n;}
 csv(){const d=this.data();if(!d)return;const rows=[['domain','mode','threshold','n','positives','roc_auc','average_precision','brier','sensitivity','specificity','precision','tn','fp','fn','tp','artifact_sha256']];for(const mode of this.modes){const e=d.modes[mode],m=e.metric;rows.push([d.domain,mode,e.threshold,m.n,m.positives,m.roc_auc,m.average_precision,m.brier,m.sensitivity,m.specificity,m.precision,...m.confusion,e.artifact_sha256].map(x=>String(x??'')));}const url=URL.createObjectURL(new Blob([rows.map(r=>r.join(',')).join('\n')+'\n'],{type:'text/csv'}));const a=document.createElement('a');a.href=url;a.download='medpredict-'+d.domain+'-local-evaluation.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
}
