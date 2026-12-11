import type {ComputedRef} from 'vue';
import {isAbort} from '../../api/client';
import {taskId} from '../../api/taskIds';
import type {JobsResponse,RegistrationApi,RegistrationId} from '../../api/registration';
import {readRegistrationBatchPage} from '../../api/registrationBatchRead';
import type {RegistrationLoadOptions,RegistrationQuery} from './contracts';
import {activeStatuses,batchString,emptyQuery,message,type RegistrationMutationState,type RegistrationOwnerState} from './registrationState';

interface RegistrationBatchContext {
  api: RegistrationApi;
  state: RegistrationOwnerState;
  active: ComputedRef<boolean>;
  mutations: RegistrationMutationState;
}

export function useRegistrationBatch({api,state,active,mutations}:RegistrationBatchContext){
  let readVersion=0,refreshGeneration=0;
  let loadedScopeSignature='';
  let read:{version:number;signature:string;promise:Promise<void>;controller:AbortController}|undefined;
  let facetsSignature='',facetsAt=0;

  function invalidateJobs(){
    readVersion++;read?.controller.abort();read=undefined;state.loading=false;
  }
  function shouldPollJobs(){
    if(!active.value)return false;
    if(mutations.hold>0)return false;
    if(state.view==='tasks')return true;
    const batch=state.batch;
    if(!batch||String(batch.batch_id)!==state.batchId||batch.projection_delayed||mutations.refreshPending)return true;
    return activeStatuses.some(status=>Number(batch.status_counts?.[status]||0)>0)
      ||batch.items.some(job=>activeStatuses.includes(String(job.status||'')));
  }
  function mergeQuery(options:RegistrationLoadOptions){
    for(const key of Object.keys(emptyQuery()) as (keyof RegistrationQuery)[]){
      const value=options[key];
      if(value===undefined)continue;
      if(key==='page'||key==='page_size'){
        const number=Number(value);
        if(Number.isSafeInteger(number)&&number>0)state.query[key]=key==='page_size'?Math.min(number,500):number;
      }else state.query[key]=String(value);
    }
    if(options.progress_batch_id!==undefined){
      const next=batchString(options.progress_batch_id);
      if(next!==state.batchId){state.batchId=next;state.batch=null;}
    }
  }
  function load(options:RegistrationLoadOptions={},background=false):Promise<void>{
    mergeQuery(options);
    if(!active.value||(options.automatic&&!shouldPollJobs()))return Promise.resolve();
    const signature=JSON.stringify({view:state.view,batchId:state.batchId,...state.query});
    if((options.automatic||options.coalesce)&&read?.signature===signature)return read.promise;
    read?.controller.abort();
    const version=++readVersion,controller=new AbortController(),requestView=state.view;
    if(!options.automatic)refreshGeneration++;
    const generation=refreshGeneration;
    const silentRefresh=Boolean((options.automatic||background)&&loadedScopeSignature===signature);
    state.loading=!silentRefresh;
    if(!options.automatic&&!background)state.error='';
    const valid=()=>active.value&&version===readVersion&&requestView===state.view;
    const promise=(async()=>{
      try{
        for(let correction=0;correction<2;correction++){
          let result:JobsResponse;
          if(requestView==='launch'){
            result=await readRegistrationBatchPage(api,{
              listQuery:{...state.query},batchId:state.batchId,refreshGeneration:generation,
            },controller.signal);
          }else{
            const params:Record<string,string|number>={paged:1,...state.query,view:'table',
              progress_batch_id:state.batchId,refresh_generation:generation};
            if(options.automatic)params.progress_detail=0;
            if(options.automatic&&facetsSignature===signature&&Date.now()-facetsAt<30000)params.include_facets=0;
            result=await api.jobs(params,controller.signal);
          }
          if(!valid())return;
          if(Object.prototype.hasOwnProperty.call(result,'status_counts'))state.statusCounts=result.status_counts||{};
          if(requestView==='launch'){
            state.batches=result.progress_batches||[];
            const batch=result.progress_batch||null;
            if(!batch&&state.batchId){
              const fallback=batchString(state.batches[0]?.batch_id);
              if(fallback!==state.batchId){
                state.batchId=fallback;state.batch=null;
                if(fallback&&!correction)continue;
              }
            }
            if(!state.batchId&&batch?.batch_id)state.batchId=batchString(batch.batch_id);
            state.batch=batch;
            state.batchRefreshGeneration=generation;
          }else{
            state.total=Math.max(0,Number(result.total??result.items?.length??0)||0);
            if(Object.prototype.hasOwnProperty.call(result,'facets')){
              state.facets=result.facets||{};facetsSignature=signature;facetsAt=Date.now();
            }
            const pages=Math.max(1,Math.ceil(state.total/state.query.page_size));
            if(state.query.page>pages){
              state.query.page=pages;
              if(!correction)continue;
              throw new Error('列表范围已变化，请刷新后重试');
            }
            state.jobs=result.items||[];
          }
          state.error='';mutations.refreshPending=false;
          loadedScopeSignature=JSON.stringify({view:requestView,batchId:state.batchId,...state.query});
          return;
        }
      }catch(error){if(valid()&&!isAbort(error))state.error=message(error);}
      finally{if(version===readVersion){state.loading=false;read=undefined;}}
    })();
    read={version,signature,promise,controller};
    return promise;
  }
  function setBatch(id:string){return load({progress_batch_id:batchString(id)});}
  function readBatchProgress(id:RegistrationId,signal:AbortSignal){return api.progress(taskId(id),signal);}
  function updateQuery(patch:Partial<RegistrationQuery>){return load({...patch,page:patch.page??1});}
  function setPage(page:number){return load({page});}
  function setSize(size:number){return load({page:1,page_size:size});}

  return {invalidateJobs,shouldPollJobs,load,setBatch,readBatchProgress,updateQuery,setPage,setSize};
}
