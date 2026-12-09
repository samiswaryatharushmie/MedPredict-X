import { Knowledge } from './knowledge';
import { DomainAnalytics } from './domain-analytics';
import { Analytics } from './analytics';
import { Component, computed, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Api, ApiError, User, Profile, Patient, Measurement, Domain, Mode, Run, Models, Scenario } from './api';
const fields = [
 {key:'age',label:'Age (years)',value:45,min:20,max:80,step:1},
 {key:'sex_code',label:'Recorded survey sex',value:2,min:1,max:2,step:1},
 {key:'bmi',label:'BMI (kg/m²)',value:29,min:1,max:100,step:.1},
 {key:'waist_cm',label:'Waist (cm)',value:95,min:1,max:250,step:.1},
 {key:'smoking_code',label:'Cigarette-smoking history',value:0,min:0,max:2,step:1},
 {key:'sitting_minutes',label:'Sitting (min/day)',value:360,min:0,max:1440,step:1},
 {key:'sleep_hours',label:'Sleep (hours/night)',value:7,min:0,max:24,step:.1},
 {key:'systolic',label:'Systolic BP (mmHg)',value:125,min:1,max:300,step:1},
 {key:'diastolic',label:'Diastolic BP (mmHg)',value:78,min:1,max:200,step:1},
 {key:'total_cholesterol',label:'Total cholesterol (mg/dL)',value:190,min:1,max:1000,step:1},
 {key:'hba1c',label:'HbA1c (%)',value:5.5,min:1,max:25,step:.1},
 {key:'hdl_cholesterol',label:'HDL (mg/dL)',value:50,min:1,max:250,step:1},
];
const types=[{key:'fasting_glucose',label:'Fasting glucose',unit:'mg/dL'},{key:'random_glucose',label:'Random glucose',unit:'mg/dL'},{key:'hba1c',label:'HbA1c',unit:'%'},{key:'weight',label:'Weight',unit:'kg'},{key:'systolic_bp',label:'Systolic BP',unit:'mmHg'},{key:'diastolic_bp',label:'Diastolic BP',unit:'mmHg'}];
function blankProfile():Profile {return {first_name:'',last_name:'',gender:'',date_of_birth:'',phone:null,email:null,height_cm:null,weight_kg:null};}
function localTime(){const d=new Date(Date.now()-60000);return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16);}
@Component({selector:'app-root',standalone:true,imports:[CommonModule,FormsModule,Analytics,Knowledge,DomainAnalytics],templateUrl:'./app.html'})
export class App {
 api=new Api(); user=signal<User|null>(null); busy=signal(false); error=signal(''); notice=signal(''); page=signal('overview');
 username=''; password=''; profiles=signal<Patient[]>([]); selected=signal<Patient|null>(null); measurements=signal<Measurement[]>([]); runs=signal<Run[]>([]); result=signal<Run|null>(null); models=signal<Models|null>(null);
 patientOffset=signal(0); runOffset=signal(0); measurementOffset=signal(0); readonly pageSize=25;
 form:Profile=blankProfile(); editing=signal<number|null>(null); patientForm=signal(false); accountName=''; accountPassword=''; kind='fasting_glucose'; measurementValue:number|null=null; measuredAt=localTime(); filterKind=signal('fasting_glucose');
 scenario=signal<Scenario|null>(null); scenarioFeature=signal('bmi'); scenarioValue:number|null=null; scenarioConfirmed=false; scenarioBusy=signal(false);
 scenarioFields=computed(()=>fields.filter(f=>f.key in (this.result()?.features||{})&&!['age','sex_code','smoking_code'].includes(f.key)));
 domains:Domain[]=['glycemic','hypertension','renal','cardiovascular'];
 domainNames:Record<Domain,string>={glycemic:'Glycemic intelligence',hypertension:'Blood pressure intelligence',renal:'Renal intelligence',cardiovascular:'Cardiovascular intelligence'};
 domain=signal<Domain>('glycemic'); analyticsDomain=signal<Domain>('glycemic');
 mode=signal<Mode>('basic'); fictional=false; values:Record<string,number|null>=Object.fromEntries(fields.map(f=>[f.key,f.value]));
 fieldList=computed(()=>{const keys=this.models()?.modes[this.mode()];return keys?fields.filter(f=>keys.includes(f.key)):[];});
 contributions=computed(()=>Object.entries(this.result()?.result.contributions||{}).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1])));
 largest=computed(()=>Math.max(.00001,...this.contributions().map(x=>Math.abs(x[1]))));
 types=types; modeNames:Record<Mode,string>={basic:'Basic assessment',lifestyle:'Lifestyle intelligence',metabolic:'Metabolic intelligence'};
 metrics=[{name:'Basic',auc:0.7631,sens:91.53,spec:46.86,precision:4.39},{name:'Lifestyle',auc:0.7218,sens:83.05,spec:54.63,precision:4.65},{name:'Metabolic',auc:0.7745,sens:83.90,spec:58.08,precision:5.06}];
 trend=computed(()=>this.measurements().filter(m=>m.kind===this.filterKind()).slice().reverse());
 trendPoints=computed(()=>{const a=this.trend();const lo=Math.min(...a.map(m=>m.value)),hi=Math.max(...a.map(m=>m.value));return a.map((m,i)=>`${a.length===1?160:16+i*288/(a.length-1)},${100-(m.value-lo)/(hi-lo||1)*80}`).join(' ');});
 trendLabel=computed(()=>types.find(t=>t.key===this.filterKind()));
 label(key:string){return fields.find(f=>f.key===key)?.label||key;}
 researcherName=''; researcherPassword='';
 isAdmin(){return this.user()?.role==='admin';}
 canResearch(){return this.isAdmin()||this.user()?.role==='researcher';}
 canViewPatients(){return this.isAdmin()||this.user()?.role==='patient';}
 workspaceName(){return this.isAdmin()?'Administration':this.canResearch()?'Research workspace':'Personal workspace';}
 createResearcher(){void this.act(async()=>{if(!this.isAdmin())return;try{const u=await this.api.request<User>('/auth/researchers','POST',{username:this.researcherName.trim(),password:this.researcherPassword});this.researcherName='';this.notice.set('Researcher account created: '+u.username);}finally{this.researcherPassword='';}});}

 async act(fn:()=>Promise<void>){if(this.busy())return;this.busy.set(true);this.error.set('');this.notice.set('');try{await fn();}catch(e){const msg=e instanceof Error?e.message:'Unexpected error';if(e instanceof ApiError&&e.status===401&&this.user()){this.reset();this.error.set('Session ended. Please sign in again.');}else this.error.set(msg);}finally{this.busy.set(false);}}
 reset(){this.researcherName='';this.researcherPassword='';this.clearScenario();this.api.clear();this.user.set(null);this.page.set('overview');this.profiles.set([]);this.selected.set(null);this.measurements.set([]);this.runs.set([]);this.result.set(null);this.models.set(null);this.domain.set('glycemic');this.analyticsDomain.set('glycemic');this.mode.set('basic');this.form=blankProfile();this.patientForm.set(false);this.editing.set(null);this.accountName='';this.accountPassword='';this.measurementValue=null;this.patientOffset.set(0);this.runOffset.set(0);this.measurementOffset.set(0);this.fictional=false;this.values=Object.fromEntries(fields.map(f=>[f.key,f.value]));}
 login(){void this.act(async()=>{try{const u=await this.api.login(this.username.trim(),this.password);this.user.set(u);this.page.set(u.role==='patient'?'patients':'overview');if(u.role==='patient'&&u.patient_id!==null)await this.loadPatient(u.patient_id);}finally{this.password='';}});}
 logout(){void this.act(async()=>{try{await this.api.logout();}finally{this.reset();}});}
 navigate(page:string){void this.act(async()=>{if((page==='patients'&&!this.canViewPatients())||(['research','analytics','overview'].includes(page)&&!this.canResearch())||(page==='accounts'&&!this.isAdmin()))return;this.page.set(page);if(page==='patients'){if(this.isAdmin())await this.loadPatients(0);else if(this.user()?.patient_id!=null)await this.loadPatient(this.user()!.patient_id!);}if(page==='research'){this.models.set(await this.api.request<Models>('/research/models?domain='+this.domain()));await this.loadRuns(0);}});}
 async loadPatients(offset:number){this.profiles.set(await this.api.request<Patient[]>(`/patients?offset=${offset}&limit=${this.pageSize}`));this.patientOffset.set(offset);}
 patientsPage(offset:number){void this.act(()=>this.loadPatients(offset));}
 async loadPatient(id:number){this.selected.set(null);this.measurements.set([]);const p=await this.api.request<Patient>(`/patients/${id}`);await this.loadMeasurements(id,0);this.selected.set(p);}
 async loadMeasurements(id:number,offset:number){this.measurements.set(await this.api.request<Measurement[]>(`/patients/${id}/measurements?offset=${offset}&limit=${this.pageSize}`));this.measurementOffset.set(offset);}
 measurementsPage(offset:number){const p=this.selected();if(p)void this.act(()=>this.loadMeasurements(p.id,offset));}
 selectPatient(p:Patient){void this.act(()=>this.loadPatient(p.id));}
 newPatient(){this.form=blankProfile();this.editing.set(null);this.patientForm.set(true);}
 editPatient(p:Patient){const {id,created_at,...profile}=p;this.form={...profile};this.editing.set(id);this.patientForm.set(true);}
 savePatient(){void this.act(async()=>{const id=this.editing();const payload={...this.form,phone:this.form.phone?.trim()||null,email:this.form.email?.trim()||null};const p=await this.api.request<Patient>(id===null?'/patients':`/patients/${id}`,id===null?'POST':'PUT',payload);this.patientForm.set(false);await this.loadPatients(0);await this.loadPatient(p.id);this.notice.set('Patient profile saved.');});}
 deletePatient(p:Patient){if(!confirm('Delete this fictional profile? Linked records may prevent deletion.'))return;void this.act(async()=>{await this.api.request<void>(`/patients/${p.id}`,'DELETE');this.selected.set(null);this.measurements.set([]);await this.loadPatients(0);this.notice.set('Profile deleted.');});}
 createAccount(){const p=this.selected();if(!p)return;void this.act(async()=>{try{await this.api.request<User>('/auth/accounts','POST',{username:this.accountName.trim(),password:this.accountPassword,patient_id:p.id});this.accountName='';this.notice.set('Patient account created.');}finally{this.accountPassword='';}});}
 addMeasurement(){const p=this.selected();if(!p)return;void this.act(async()=>{const t=types.find(x=>x.key===this.kind);if(!t||this.measurementValue===null)throw Error('Enter a measurement.');await this.api.request<Measurement>(`/patients/${p.id}/measurements`,'POST',{kind:t.key,value:this.measurementValue,unit:t.unit,measured_at:new Date(this.measuredAt).toISOString()});this.measurementValue=null;this.filterKind.set(t.key);await this.loadMeasurements(p.id,0);this.notice.set('Measurement saved.');});}
 changeDomain(domain:Domain){void this.act(async()=>{this.clearScenario();this.result.set(null);this.fictional=false;this.models.set(null);this.domain.set(domain);this.mode.set('basic');this.models.set(await this.api.request<Models>('/research/models?domain='+domain));});}
 changeMode(mode:Mode){this.clearScenario();this.mode.set(mode);this.result.set(null);this.fictional=false;}
 runAssessment(){void this.act(async()=>{if(!this.fictional)throw Error('Confirm fictional inputs.');const entries=this.fieldList().map(f=>[f.key,this.values[f.key]] as const);if(entries.some(x=>typeof x[1]!=='number'||!Number.isFinite(x[1])))throw Error('Complete all model inputs.');this.clearScenario();this.result.set(await this.api.request<Run>('/research/runs','POST',{domain:this.domain(),mode:this.mode(),fictional_data:true,features:Object.fromEntries(entries)}));await this.loadRuns(0);this.notice.set('Experimental run saved.');});}
 clearScenario(){this.scenario.set(null);this.scenarioFeature.set('bmi');this.scenarioValue=null;this.scenarioConfirmed=false;}
 changeScenarioFeature(key:string){this.scenarioFeature.set(key);this.scenarioValue=null;this.scenario.set(null);}
 modelName(name:string){return ({logistic:'Logistic regression',logistic_sigmoid:'Calibrated logistic regression',hist_gradient:'Histogram gradient boosting',hist_gradient_sigmoid:'Calibrated histogram gradient boosting',random_forest:'Random forest',random_forest_sigmoid:'Calibrated random forest'} as Record<string,string>)[name]||name;}
 compareScenario(){void this.act(async()=>{const r=this.result();const feature=this.scenarioFeature();const value=this.scenarioValue;this.scenario.set(null);if(!r||!this.scenarioConfirmed||typeof value!=='number'||!Number.isFinite(value))throw Error('Choose a fictional alternative value and confirm fictional inputs.');this.scenarioBusy.set(true);try{this.scenario.set(await this.api.request<Scenario>('/research/scenarios','POST',{baseline:{domain:r.domain,mode:r.mode,fictional_data:true,features:r.features},feature,alternative_value:value}));}finally{this.scenarioBusy.set(false);}});}
 async loadRuns(offset:number){this.runs.set(await this.api.request<Run[]>(`/research/runs?offset=${offset}&limit=${this.pageSize}`));this.runOffset.set(offset);}
 runsPage(offset:number){void this.act(()=>this.loadRuns(offset));}
 openRun(r:Run){void this.act(async()=>{this.clearScenario();this.result.set(await this.api.request<Run>(`/research/runs/${r.id}`));});}
}
