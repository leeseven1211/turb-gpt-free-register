import {computed,getCurrentInstance,onBeforeUnmount,reactive,ref} from 'vue';
import {isAbort} from '../../api/client';
import {notifyToast, type ToastOptions} from '../../shared/toast';
import {createRegistrationApi,type RegistrationSummary} from '../../api/registration';
import type {RegistrationDeps} from './contracts';
import {activeStatuses,terminalStatuses,emptyQuery,emptyDetail,message,type RegistrationOwnerState,type RegistrationMutationState} from './registrationState';
import {useRegistrationBatch} from './useRegistrationBatch';
import {useRegistrationDetail} from './useRegistrationDetail';
import {createRegistrationActions} from './registrationActions';

const metadataCacheMs=10000;

export function useRegistration(deps:RegistrationDeps){
  const api=deps.api||createRegistrationApi(),visible=ref(Boolean(deps.visible)),docVisible=ref(!document.hidden);
  let disposed=false;
  const active=computed(()=>visible.value&&docVisible.value&&!disposed);
  const state=reactive<RegistrationOwnerState>({jobs:[],total:0,batch:null,batches:[],meta:null,summary:null,view:deps.view||'launch',loading:false,error:'',
    query:emptyQuery(),batchId:'',batchRefreshGeneration:0,statusCounts:{},facets:{},creating:false,pendingActions:{},lastCreate:null,lastAction:null,detail:emptyDetail(),metaError:''});
  const creating=computed(()=>state.creating);
  const registrationUnavailable=computed(()=>{
    const feature=state.meta?.capabilities?.features?.register;
    if(state.metaError)return state.metaError;
    if(!state.meta)return state.metaError||'注册资格未确认，请刷新后重试';
    return feature?.enabled===true?'':String(feature?.reason||'注册资格未确认，请刷新后重试');
  });
  const notify=(text:string,options?:ToastOptions)=>notifyToast(text,options,deps.notify);
  let summaryVersion=0,metaVersion=0;
  let jobsTimer:number|undefined,summaryTimer:number|undefined;
  let summaryRead:{version:number;promise:Promise<void>;controller:AbortController}|undefined;
  let metaRead:{version:number;promise:Promise<void>;controller:AbortController}|undefined;
  let metaAt=0,metadataDirty=true;
  const mutations:RegistrationMutationState={hold:0,refreshPending:false};
  const batch=useRegistrationBatch({api,state,active,mutations});
  const {invalidateJobs,shouldPollJobs,load,setBatch,readBatchProgress,updateQuery,setPage,setSize}=batch;
  const detail=useRegistrationDetail({api,deps,state,docVisible,isDisposed:()=>disposed});
  const {invalidateDetail,refreshDetail,openLog,closeDetail,compare}=detail;
  const {create,action,executeAction,batchActions}=createRegistrationActions({api,deps,state,
    registrationUnavailable,mutations,notify,invalidatePageReads,load,closeDetail,refreshDetail});

  function invalidatePageReads(){
    invalidateJobs();summaryVersion++;summaryRead?.controller.abort();summaryRead=undefined;
    metaVersion++;metaRead?.controller.abort();metaRead=undefined;
  }
  function clearPageTimers(){window.clearInterval(jobsTimer);window.clearInterval(summaryTimer);jobsTimer=summaryTimer=undefined;}
  function applySummary(value:RegistrationSummary){state.summary=value;}
  function renderEmailSupply(value:RegistrationSummary['email_supply']){state.summary={...(state.summary||{}),email_supply:value||{}};}
  function loadSummary():Promise<void>{
    if(!active.value)return Promise.resolve();
    summaryRead?.controller.abort();
    const version=++summaryVersion,controller=new AbortController();
    const promise=(async()=>{
      try{const result=await api.summary(controller.signal);if(version===summaryVersion&&active.value)applySummary(result);}
      catch(error){if(version===summaryVersion&&active.value&&!isAbort(error))renderEmailSupply({status:'error',reason:'本地库存读取失败，请稍后重试'});}
      finally{if(version===summaryVersion)summaryRead=undefined;}
    })();
    summaryRead={version,promise,controller};return promise;
  }
  function ensureMeta(force=false):Promise<void>{
    if(metaRead)return metaRead.promise;
    if(force)metadataDirty=true;
    if(!active.value)return Promise.resolve();
    if(!metadataDirty&&state.meta&&Date.now()-metaAt<metadataCacheMs)return Promise.resolve();
    const version=++metaVersion,controller=new AbortController();
    const promise=(async()=>{
      try{
        const value:any=await api.metadata(controller.signal);
        if(version!==metaVersion||!active.value)return;
        state.meta={...value,sources:Array.isArray(value.sources)?value.sources:[]};state.metaError='';metaAt=Date.now();metadataDirty=false;
      }catch(error){
        if(version===metaVersion&&active.value&&!isAbort(error)){
          const detail=message(error);
          state.metaError=/[\u3400-\u9fff]/.test(detail)?detail:`邮箱来源读取失败，请稍后重试${detail?`（${detail}）`:''}`;
        }
      }
      finally{if(version===metaVersion)metaRead=undefined;}
    })();
    metaRead={version,promise,controller};return promise;
  }
  function startPageReads(refreshMeta=false){
    clearPageTimers();
    if(!active.value)return;
    void ensureMeta(refreshMeta);void load({coalesce:true},true);void loadSummary();
    jobsTimer=window.setInterval(()=>{void load({automatic:true});},5000);
    summaryTimer=window.setInterval(()=>{if(!summaryRead)void loadSummary();void ensureMeta(true);},10000);
  }
  function setVisible(value:boolean){
    if(visible.value===value)return;
    visible.value=value;
    if(!value){clearPageTimers();invalidatePageReads();}
    else startPageReads(true);
  }
  function setView(value:'launch'|'tasks'){
    if(!['launch','tasks'].includes(value)||state.view===value)return;
    state.view=value;invalidateJobs();void load({coalesce:true});
  }

  function visibilityChanged(){
    docVisible.value=!document.hidden;
    if(!docVisible.value){clearPageTimers();invalidatePageReads();invalidateDetail();}
    else{startPageReads(true);if(state.detail.id!==null)void refreshDetail();}
  }
  function dispose(){
    disposed=true;clearPageTimers();invalidatePageReads();invalidateDetail();
    document.removeEventListener('visibilitychange',visibilityChanged);
  }
  document.addEventListener('visibilitychange',visibilityChanged);
  if(getCurrentInstance())onBeforeUnmount(dispose);
  return {state,active,creating,registrationUnavailable,ensureMeta,load,loadSummary,renderEmailSupply,applySummary,setVisible,setView,
    setBatch,updateQuery,setPage,setSize,shouldPollJobs,create,action,executeAction,compare,openLog,refreshDetail,closeDetail,notify,
    terminalStatuses,activeStatuses,batchActions,readBatchProgress,dispose};
}
