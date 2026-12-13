import { Component, Input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Api, ApiError } from './api';
interface DocumentReply {
  status:'evidence'|'generated'|'unsupported'|'fallback'; answer:string; version:string;
  warning:string; model:string|null; sha256:string; page_count:number|null; chunk_count:number;
  evidence:{id:string;page:number|null;text:string}[];
}
@Component({selector:'mp-document-research',standalone:true,imports:[FormsModule],templateUrl:'./document-research.html'})
export class DocumentResearch {
  @Input({required:true}) api!:Api;
  file:File|null=null; kind:'pdf'|'txt'='txt'; question=''; confirmed=false;
  mode:'fast'|'deep'='fast'; generate=false;
  busy=signal(false); error=signal(''); reply=signal<DocumentReply|null>(null);
  choose(event:Event){
    this.clear(); const input=event.target as HTMLInputElement; const f=input.files?.[0];
    if(!f)return;
    const ext=f.name.split('.').pop()?.toLowerCase();
    if((ext!=='pdf'&&ext!=='txt')||!f.size||f.size>2*1024*1024){this.error.set('Choose a nonempty PDF or UTF-8 text file up to 2 MiB.');input.value='';return;}
    this.file=f;this.kind=ext;
  }
  clear(){this.file=null;this.confirmed=false;this.reply.set(null);this.error.set('');}
  private encode(f:File):Promise<string>{return new Promise((resolve,reject)=>{const r=new FileReader();r.onerror=()=>reject(new Error('Cannot read file'));r.onload=()=>{const s=r.result;if(typeof s!=='string'||!s.includes(',')){reject(new Error('Cannot read file'));return;}resolve(s.slice(s.indexOf(',')+1));};r.readAsDataURL(f);});}
  async ask(){
    if(!this.file||!this.confirmed||!this.question.trim()||this.busy())return;
    this.busy.set(true);this.error.set('');this.reply.set(null);
    try{const file_base64=await this.encode(this.file);this.reply.set(await this.api.request<DocumentReply>('/knowledge/documents/ask','POST',{file_type:this.kind,file_base64,question:this.question,fictional_only:true,mode:this.mode,generate_answer:this.generate}));}
    catch(e){this.error.set(e instanceof ApiError?e.message:'Unable to read or process the document.');}
    finally{this.busy.set(false);}
  }
}
