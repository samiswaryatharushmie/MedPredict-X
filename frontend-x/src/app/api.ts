export interface User { id:number; username:string; role:'admin'|'patient'|'researcher'; patient_id:number|null }
export interface Login { access_token:string; token_type:string; expires_in:number; user:User }
export interface Profile { first_name:string; last_name:string; gender:string; date_of_birth:string; phone:string|null; email:string|null; height_cm:number|null; weight_kg:number|null }
export interface Patient extends Profile { id:number; created_at:string }
export interface Measurement { id:number; kind:string; value:number; unit:string; measured_at:string; patient_id:number }
export type Domain = 'glycemic'|'hypertension'|'renal'|'cardiovascular';
export type Mode = 'basic'|'lifestyle'|'metabolic';
export interface Run { id:number; domain:Domain; mode:Mode; artifact_sha256:string; features:Record<string,number>; created_at:string; result:{ target:string; model:string; baseline_probability:number; probability:number; contributions:Record<string,number>; additivity_error:number; warning:string; artifact_sha256:string; versions:Record<string,string> } }
export interface Models { domain:Domain; purpose:string; modes:Record<Mode,string[]>; validation:string; fictional_data_only:boolean }
export class ApiError extends Error { constructor(public status:number, message:string){super(message);} }
export class Api {
  private token = '';
  private base = 'http://127.0.0.1:8000';
  async request<T>(path:string, method='GET', body?:unknown):Promise<T> {
    const headers:Record<string,string> = {Accept:'application/json'};
    if(this.token) headers['Authorization']='Bearer '+this.token;
    if(body!==undefined) headers['Content-Type']='application/json';
    let res:Response;
    try { res=await fetch(this.base+path,{method,headers,body:body===undefined?undefined:JSON.stringify(body),cache:'no-store'}); }
    catch { throw new ApiError(0,'Cannot reach FastAPI. Start the backend on port 8000.'); }
    if(!res.ok){
      const data=await res.json().catch(()=>null);
      const msg=typeof data?.detail==='string'?data.detail:Array.isArray(data?.detail)?data.detail.map((x:{msg?:string})=>x.msg||'Invalid input').join('; '):'Request failed';
      throw new ApiError(res.status,`HTTP ${res.status}: ${msg}`);
    }
    if(res.status===204) return undefined as T;
    return await res.json() as T;
  }
  async login(username:string,password:string):Promise<User>{
    this.clear(); const data=await this.request<Login>('/auth/login','POST',{username,password}); this.token=data.access_token; return data.user;
  }
  clear(){this.token='';}
  async logout(){try{await this.request<void>('/auth/logout','POST');}finally{this.clear();}}
}

export interface Scenario { domain:Domain; mode:Mode; feature:string; baseline_value:number; alternative_value:number; baseline_probability:number; alternative_probability:number; delta:number; model:string; target:string; artifact_sha256:string; elapsed_ms:number; warning:string }
