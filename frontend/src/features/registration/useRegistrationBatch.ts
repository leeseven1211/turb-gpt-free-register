import type {ComputedRef} from 'vue';
import {isAbort} from '../../api/client';
import {taskId} from '../../api/taskIds';
import type {RegistrationApi,RegistrationId} from '../../api/registration';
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
  let read:{signature:string;promise:Promise<void>;controller:AbortController}|undefined;
  const scopeSignature=()=>JSON.stringify({batchId:state.batchId,...state.query});

  function invalidateJobs(){
    readVersion++;read?.controller.abort();read=undefined;state.loading=false;
  }
  function shouldPollJobs(){
    if(!active.value)return false;
    if(mutations.hold>0)return false;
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
    const signature=scopeSignature();
    if((options.automatic||options.coalesce)&&read?.signature===signature)return read.promise;
    read?.controller.abort();
    const version=++readVersion,controller=new AbortController();
    if(!options.automatic)refreshGeneration++;
    const generation=refreshGeneration;
    const silentRefresh=Boolean((options.automatic||background)&&loadedScopeSignature===signature);
    state.loading=!silentRefresh;
    if(!options.automatic&&!background)state.error='';
    const valid=()=>active.value&&version===readVersion;
    const promise=(async()=>{
      try{
        for(let correction=0;correction<2;correction++){
          const result=await readRegistrationBatchPage(api,{
            listQuery:{...state.query},batchId:state.batchId,refreshGeneration:generation,
          },controller.signal);
          if(!valid())return;
          if(Object.prototype.hasOwnProperty.call(result,'status_counts'))state.statusCounts=result.status_counts||{};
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
          state.error='';mutations.refreshPending=false;
          loadedScopeSignature=scopeSignature();
          return;
        }
      }catch(error){if(valid()&&!isAbort(error))state.error=message(error);}
      finally{if(version===readVersion){state.loading=false;read=undefined;}}
    })();
    read={signature,promise,controller};
    return promise;
  }
  function setBatch(id:string){return load({progress_batch_id:batchString(id)});}
  function readBatchProgress(id:RegistrationId,signal:AbortSignal){return api.progress(taskId(id),signal);}

  return {invalidateJobs,load,setBatch,readBatchProgress};
}
