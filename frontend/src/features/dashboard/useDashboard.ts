import {computed,onBeforeUnmount,onMounted,ref,watch} from 'vue';
import type {DailyRegistrationQuery,DashboardApi,RecentDataDays} from '../../api/dashboard';
import type {DashboardDeps} from './contracts';

export const DASHBOARD_POLL_MS = 20000;

const num=(value:any)=>Number(value||0);

function normalizeExtract(payload:any){
  if(!payload||typeof payload!=='object'||payload.ok!==true)return null;
  return {
    today_extracted:num(payload.today_extracted),
    today_plus_confirmed:num(payload.today_plus_confirmed),
    awaiting_payment:num(payload.awaiting_payment),
    processing:num(payload.processing),
    all:num(payload.all),
    providers:Array.isArray(payload.providers)?payload.providers.filter((item:any)=>item&&typeof item==='object'):[],
  };
}

export function proxyLabel(platform:any){
  const value=String(platform||'').trim();
  return ({'1024proxy':'1024Proxy','711proxy':'711Proxy',manual:'手动代理池','1024':'1024Proxy',pool:'静态代理池',none:'直连',direct:'直连'} as Record<string,string>)[value.toLowerCase()]||value||'未配置';
}

export function useDashboard(api:DashboardApi,deps:DashboardDeps={}){
  const data=ref<any>(null);
  const extract=ref<any>(null);
  const caps=ref<any>({});
  const daily=ref<any>(null);
  const dailyLoading=ref(false);
  const dailyError=ref('');
  const dailyUpdatedAt=ref<string|null>(null);
  const dailyRequestedRange=ref<DailyRegistrationQuery>({recentDataDays:3});
  const dailyDisplayedRange=ref<{from?:string;to?:string;recentDataDays?:RecentDataDays}|null>(null);
  const dailyDisplayedQueryKey=ref('');
  const loading=ref(false);
  const error=ref('');
  const updatedAt=ref<number|null>(null);
  const visible=ref(Boolean(deps.visible));
  const loaded=ref(false);
  let timer:number|undefined,controller:AbortController|undefined,dailyController:AbortController|undefined,inflight:Promise<void>|undefined,dailyInflight:Promise<void>|undefined,dailyInflightKey='',corePending=false,disposed=false,epoch=0,dailyEpoch=0;
  let dailyQuery:DailyRegistrationQuery={recentDataDays:3};
  const dailyQueryKey=(query:DailyRegistrationQuery)=>query.recentDataDays!==undefined
    ? JSON.stringify(['recent',query.recentDataDays])
    : JSON.stringify(['custom',query.from||'',query.to||'']);

  function loadDaily(query?:DailyRegistrationQuery):Promise<void>{
    if(disposed||!visible.value||document.hidden||!api.registrationDaily)return Promise.resolve();
    const selected:DailyRegistrationQuery=query===undefined?dailyQuery:{...query};
    const key=dailyQueryKey(selected);
    if(dailyInflight&&dailyInflightKey===key)return dailyInflight;
    dailyQuery=selected;
    dailyRequestedRange.value=selected;
    const current=++dailyEpoch;
    dailyController?.abort();
    dailyController=new AbortController();
    dailyLoading.value=true;
    dailyError.value='';
    const signal=dailyController.signal;
    const pending=(async()=>{
      try{
        const result=await api.registrationDaily?.(selected,signal);
        if(current!==dailyEpoch||!visible.value||document.hidden)return;
        if(!result||result.ok===false)throw new Error(result?.message||'每日注册统计读取失败');
        daily.value=result;
        dailyDisplayedRange.value={
          from:typeof result.date_from==='string'?result.date_from:undefined,
          to:typeof result.date_to==='string'?result.date_to:undefined,
          ...(selected.recentDataDays!==undefined?{recentDataDays:selected.recentDataDays}:{}),
        };
        dailyDisplayedQueryKey.value=key;
        dailyUpdatedAt.value=typeof result.updated_at==='string'?result.updated_at:new Date().toISOString();
      }catch(cause:any){
        if(current===dailyEpoch&&!String(cause?.name||'').includes('Abort')){
          dailyError.value=cause?.message||'每日注册统计读取失败';
        }
      }finally{
        if(current===dailyEpoch){dailyLoading.value=false;dailyInflight=undefined;}
      }
    })();
    dailyInflight=pending;
    dailyInflightKey=key;
    return pending;
  }

  function setVisible(value:boolean){
    if(disposed||visible.value===Boolean(value))return;
    visible.value=Boolean(value);epoch++;dailyEpoch++;controller?.abort();dailyController?.abort();inflight=undefined;dailyInflight=undefined;corePending=false;
    if(visible.value){schedule();void load(true);}
    else{if(timer)window.clearInterval(timer);timer=undefined;loading.value=false;dailyLoading.value=false;dailyInflightKey='';}
  }

  function schedule(){
    if(timer)window.clearInterval(timer);
    timer=window.setInterval(()=>void load(true),DASHBOARD_POLL_MS);
  }

  function load(silent=false):Promise<void>{
    if(disposed||!visible.value||document.hidden)return Promise.resolve();
    const quiet=silent&&loaded.value;
    if(inflight){
      if(!quiet&&corePending)loading.value=true;
      return inflight;
    }
    void loadDaily();
    const current=++epoch;controller?.abort();controller=new AbortController();corePending=true;if(!quiet)loading.value=true;if(!silent)error.value='';
    const signal=controller.signal;
    const isCurrent=()=>current===epoch&&visible.value&&!document.hidden;
    const core=(async()=>{
      try{
        const result=await api.dashboard(signal);
        if(!isCurrent())return;
        data.value=result;
        loaded.value=true;
        error.value='';
        updatedAt.value=Date.now();
        deps.onReady?.();
      }catch(e:any){
        if(isCurrent()&&!String(e?.name||'').includes('Abort')){
          error.value=e?.message||'总览加载失败';
        }
      }finally{
        if(current===epoch){corePending=false;loading.value=false;}
      }
    })();
    const capabilities=(async()=>{
      try{
        const result=await api.capabilities(signal);
        if(!isCurrent()||result==null)return;
        caps.value=result||{};
        deps.onCapabilities?.(caps.value);
      }catch{}
    })();
    const extractSummary=(async()=>{
      try{
        const result=await api.extractSummary?.(signal);
        if(isCurrent())extract.value=normalizeExtract(result);
      }catch{
        if(isCurrent())extract.value=null;
      }
    })();
    // Keep one refresh in flight while auxiliary reads finish; loading follows only the core read.
    const pending=Promise.allSettled([core,capabilities,extractSummary]).then(()=>{
      if(current===epoch)inflight=undefined;
    });
    inflight=pending;return pending;
  }

  const onVisibility=()=>{
    if(!document.hidden&&visible.value)void load(true);
    else{epoch++;dailyEpoch++;controller?.abort();dailyController?.abort();inflight=undefined;dailyInflight=undefined;dailyInflightKey='';corePending=false;loading.value=false;dailyLoading.value=false;}
  };

  onMounted(()=>{
    document.addEventListener('visibilitychange',onVisibility);
    if(visible.value){schedule();void load();}
  });
  onBeforeUnmount(()=>{
    disposed=true;visible.value=false;epoch++;dailyEpoch++;inflight=undefined;dailyInflight=undefined;dailyInflightKey='';corePending=false;loading.value=false;dailyLoading.value=false;
    document.removeEventListener('visibilitychange',onVisibility);
    controller?.abort();
    dailyController?.abort();
    if(timer)window.clearInterval(timer);
    timer=undefined;
  });
  watch(()=>deps.visible,value=>setVisible(Boolean(value)));

  const hasData=computed(()=>Boolean(data.value));
  const dailyScopeCurrent=computed(()=>{
    if(!daily.value||!dailyRequestedRange.value)return true;
    return dailyQueryKey(dailyRequestedRange.value)===dailyDisplayedQueryKey.value;
  });
  return {data,extract,caps,daily,dailyLoading,dailyError,dailyUpdatedAt,dailyRequestedRange,dailyDisplayedRange,dailyScopeCurrent,loading,error,updatedAt,visible,hasData,load,loadDaily,setVisible};
}
