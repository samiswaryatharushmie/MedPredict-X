import { Component, Input, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Api, ApiError } from './api';
import { DocumentResearch } from './document-research';
interface ResearchReply { status:'generated'|'unsupported'|'fallback'; model:string; answer:string; version:string; warning:string; evidence:{id:string;title:string;text:string;sources:{title:string;url:string;reviewed:string}[]}[] }
interface Topic { id:string; category:string; question:string }
interface Reply { status:'matched'|'unsupported'; title:string; answer:string; version:string; sources:{title:string;url:string;reviewed:string}[] }
@Component({selector:'mp-knowledge',standalone:true,imports:[CommonModule,FormsModule,DocumentResearch],templateUrl:'./knowledge.html'})
export class Knowledge implements OnInit {
  @Input({required:true}) api!:Api;
  @Input() researchEnabled=false;
  researchQuestion=''; researchMode:'fast'|'deep'='fast'; fictionalOnly=false;
  researchQuestions=signal<string[]>([]); researchReply=signal<ResearchReply|null>(null); researchBusy=signal(false); researchError=signal('');
  async loadResearch(){try{const r=await this.api.request<{questions:string[]}>('/knowledge/research/questions');this.researchQuestions.set(r.questions);}catch(e){this.researchError.set('Research assistant unavailable. Check backend and permissions.');}}
  async askResearch(){if(this.researchBusy()||!this.fictionalOnly||!this.researchQuestion.trim())return;
    this.researchBusy.set(true);this.researchError.set('');this.researchReply.set(null);
    try{this.researchReply.set(await this.api.request<ResearchReply>('/knowledge/research/ask','POST',{question:this.researchQuestion,mode:this.researchMode,fictional_only:true}));}
    catch(e){this.researchError.set(e instanceof ApiError && e.status===401?'Session ended. Sign in again.':'Research assistant request failed. Check the backend.');}
    finally{this.researchBusy.set(false);}
  }
  question=''; topics=signal<Topic[]>([]); reply=signal<Reply|null>(null); busy=signal(false); error=signal(''); version=signal('');
  async ngOnInit(){if(this.researchEnabled)void this.loadResearch();try{const data=await this.api.request<{version:string;topics:Topic[]}>('/knowledge/topics');this.topics.set(data.topics);this.version.set(data.version);}catch(e){this.fail(e);}}
  fail(e:unknown){this.error.set(e instanceof ApiError && e.status===401?'Session ended. Sign out and sign in again.': 'Knowledge service unavailable. Check the backend and reopen this page.');}
  async ask(question:string){if(this.busy()||!question.trim()||question.length>240)return;this.busy.set(true);this.error.set('');this.reply.set(null);this.question='';try{this.reply.set(await this.api.request<Reply>('/knowledge/ask','POST',{question}));}catch(e){this.fail(e);}finally{this.busy.set(false);}}
}
