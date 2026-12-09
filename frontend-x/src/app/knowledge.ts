import { Component, Input, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Api, ApiError } from './api';
interface Topic { id:string; category:string; question:string }
interface Reply { status:'matched'|'unsupported'; title:string; answer:string; version:string; sources:{title:string;url:string;reviewed:string}[] }
@Component({selector:'mp-knowledge',standalone:true,imports:[CommonModule,FormsModule],templateUrl:'./knowledge.html'})
export class Knowledge implements OnInit {
  @Input({required:true}) api!:Api;
  question=''; topics=signal<Topic[]>([]); reply=signal<Reply|null>(null); busy=signal(false); error=signal(''); version=signal('');
  async ngOnInit(){try{const data=await this.api.request<{version:string;topics:Topic[]}>('/knowledge/topics');this.topics.set(data.topics);this.version.set(data.version);}catch(e){this.fail(e);}}
  fail(e:unknown){this.error.set(e instanceof ApiError && e.status===401?'Session ended. Sign out and sign in again.': 'Knowledge service unavailable. Check the backend and reopen this page.');}
  async ask(question:string){if(this.busy()||!question.trim()||question.length>240)return;this.busy.set(true);this.error.set('');this.reply.set(null);this.question='';try{this.reply.set(await this.api.request<Reply>('/knowledge/ask','POST',{question}));}catch(e){this.fail(e);}finally{this.busy.set(false);}}
}
