<script setup lang="ts">
import {computed, onMounted, ref, watch} from 'vue';
import RegistrationBatchPanel from './RegistrationBatchPanel.vue';
import {useNativeDialog} from '../../shared/useNativeDialog';
import DiagnosticPanel from '../tasks/detail/DiagnosticPanel.vue';
import type {RegistrationDeps} from './contracts';
import {useRegistration} from './useRegistration';
import './registration.css';

const props=defineProps<{deps:RegistrationDeps}>();
const owner=useRegistration({...props.deps,view:'launch'});
const {state}=owner;
const logDialog=ref<HTMLDialogElement>();
useNativeDialog(logDialog,()=>state.detail.id!==null,()=>owner.active.value);
const count=ref(1),workers=ref(3),source=ref(''),debug=ref(false);
const launch=computed(()=>state.view==='launch');
const activeCount=computed(()=>state.statusCounts.active??['pending','running','stopping'].reduce((total,key)=>total+Number((Object.keys(state.statusCounts).length?state.statusCounts:state.batch?.status_counts||{})[key]||0),0));
const manualMode=computed(()=>Boolean(state.meta?.manual_mode));
const confirmingStart = ref(false);
const filterSourceOptions=computed(()=>{const values=new Map((state.meta?.sources||[]).map(item=>[String(item.value),{value:String(item.value),label:item.label||String(item.value)}]));const facets=state.facets.email_source;for(const item of Array.isArray(facets)?facets:[]){const value=String(typeof item==='object'?item.value:item);if(!values.has(value))values.set(value,{value,label:typeof item==='object'?item.label||value:value});}return [...values.values()];});
const sourceOptions=computed(()=>manualMode.value?[{value:'manual',label:'手动配置邮箱'}]:(state.meta?.sources?.filter(item=>item.enabled===true)||[]));
const launchBlock=computed(()=>state.metaError || (state.meta && (
  owner.registrationUnavailable.value || (!sourceOptions.value.length
    ? '没有可用的邮箱来源。请先导入本地邮箱，再重新选择。'
    : '')
)) || '');
const launchHint=computed(()=>launchBlock.value || (
  state.metaError || (!state.meta ? '正在读取邮箱来源…' :
  manualMode.value ? '使用手动配置的邮箱来源。' :
  !source.value ? '请选择本批使用的邮箱来源。' : '')
));
const supply=computed(()=>state.summary?.email_supply||{}), supplyValue=(key:string)=>{const value=supply.value[key];return Number.isInteger(value)&&Number(value)>=0?value:(supply.value.status==='error'?'读取失败':'未知');}, supplyHint=computed(()=>`仅统计本地库存；用完后请手动导入；邮箱由 Email Butler 等邮箱服务准备${supply.value.reason?`；${supply.value.reason}`:''}`);
const inventoryMetrics=computed(()=>[
  {label:'已注册', value:state.summary?.accounts ?? '—'},
  {label:'本地邮箱总数', value:supplyValue('total')},
  {label:'本地可用', value:supplyValue('available')},
  {label:'本地已用', value:supplyValue('used')},
  {label:'本地失败', value:supplyValue('failed')},
]);
const driverLabel=(value:any)=>state.meta?.registration_drivers?.find(item=>String(item.value)===String(value))?.label||({protocol:'本地优化 Protocol（历史）',protocol_oss:'开源 Protocol（历史）',protocol_oss_2:'开源protocol-2',sentinel_rs:'Rust sentinel-rs',roxy:'本地 Roxy',roxy_oss:'开源 Roxy（历史）'} as Record<string,string>)[String(value||'')]||String(value||'未知');
const sourceLabel=(value:any)=>filterSourceOptions.value.find(item=>String(item.value)===String(value))?.label||String(value||'-');
const statusLabel=(value:any)=>({pending:'排队中',queued:'排队中',waiting:'等待中',running:'运行中',stopping:'停止中',success:'成功',failed:'失败',partial_success:'部分成功',cancelled:'已取消',stopped:'已停止',interrupted:'执行中断',request_unknown:'失败',manual_reconcile:'失败',attention_required:'失败',unsupported:'不支持',deactivated:'已停用',debug_paused:'调试暂停',password_confirmation_pending:'失败·密码响应缺失'} as Record<string,string>)[String(value)]||String(value||'等待中');
function statusTone(job:any):'success'|'danger'|'warning'|'active'|'neutral'{
  const raw=String(job?.debug_state==='paused'?'debug_paused':job?.display_status||job?.status||'');
  if(raw==='success')return 'success';
  if(['partial_success','debug_paused','stopping'].includes(raw))return 'warning';
  if(['running','pending','queued','waiting'].includes(raw))return 'active';
  if(['failed','interrupted','request_unknown','manual_reconcile','attention_required','unsupported','deactivated','password_confirmation_pending'].includes(raw))return 'danger';
  return 'neutral';
}
const ask=async(message:string)=>props.deps.confirm?await props.deps.confirm(message):window.confirm(message);
function setVisible(value:boolean){owner.setVisible(value);}
function setView(value:'launch'|'tasks'){owner.setView(value==='tasks'?'launch':value);}
function logBackdrop(event:MouseEvent){const dialog=logDialog.value;if(!dialog||event.target!==dialog)return;const box=dialog.getBoundingClientRect();if(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom)owner.closeDetail();}
async function start(){
  if (state.creating || confirmingStart.value) return;
  if(launchBlock.value){owner.notify(launchBlock.value);return;}
  const c=Number(count.value),w=Number(workers.value);
  if(!Number.isSafeInteger(c)||c<1){owner.notify('注册数量必须为有效的正整数');return;}
  if(!Number.isSafeInteger(w)||w<1){owner.notify('并发线程数必须为有效的正整数');return;}
  if(!sourceOptions.value.some(item => item.value === source.value)){owner.notify('请选择本次注册使用的邮箱来源');return;}
  const payload = {count:c, workers:w, email_source:source.value, debug_enabled:debug.value};
  confirmingStart.value = true;
  try {
    if (activeCount.value > 0 && !await ask(`当前任务表里已有 ${activeCount.value} 个任务在跑或排队，这次会再加 ${c} 个，确定继续？`)) return;
    const receipt = await owner.create(payload);
    if (Number.isSafeInteger(receipt?.workers) && receipt.workers > 0) workers.value = receipt.workers;
  } catch {} finally {
    confirmingStart.value = false;
  }
}
async function action(kind:'cancelAll'|'stopBatch'|'cancelBatch'|'retryBatch'|'stop'|'delete'|'retry'|'deleteBulk'|'retryBulk',job?:any){
  try{await owner.executeAction(kind,job,[],debug.value);}catch{}
}
function chooseBatch(value:string){void owner.setBatch(value);}
async function compareDebug(){if(state.detail.id==null)return;try{await owner.compare(state.detail.id);}catch{}}
defineExpose({create:owner.create,runAction:owner.executeAction,setBatch:owner.setBatch,loadSources:()=>owner.ensureMeta(true),load:owner.load,ensureMeta:owner.ensureMeta,setVisible,setView,loadSummary:owner.loadSummary,renderEmailSupply:owner.renderEmailSupply,applySummary:owner.applySummary,action:owner.action,openLog:owner.openLog,closeDetail:owner.closeDetail});
watch([manualMode,sourceOptions],()=>{if(manualMode.value)source.value='manual';else if(!sourceOptions.value.some(item=>item.value===source.value))source.value='';},{immediate:true});
onMounted(()=>{void owner.ensureMeta();});
</script>
<template>
  <div class="registration-vue-page" :data-view="state.view">
    <section v-show="launch" class="registration-launch">
      <dl class="registration-summary" aria-label="注册与本地邮箱概览">
        <div v-for="item in inventoryMetrics" :key="item.label">
          <dt>{{ item.label }}</dt>
          <dd>{{ typeof item.value === 'number' ? item.value.toLocaleString('zh-CN') : item.value }}</dd>
        </div>
      </dl>

      <section class="registration-launch-panel" aria-labelledby="registration-launch-title">
        <h2 id="registration-launch-title">新建注册批次</h2>
        <form novalidate @submit.prevent="start">
          <div class="registration-launcher">
            <label>邮箱来源
              <select v-model="source" :disabled="!state.meta||manualMode||!sourceOptions.length"
                :aria-describedby="launchHint ? 'registration-launch-hint registrationEmailSupplyHint' : 'registrationEmailSupplyHint'">
                <option value="">请选择本次邮箱来源</option>
                <option v-for="item in sourceOptions" :key="String(item.value)" :value="String(item.value)">{{ item.label||item.value }}</option>
              </select>
            </label>
            <label>注册数量<input v-model.number="count" min="1" type="number" inputmode="numeric"></label>
            <label>并发线程<input v-model.number="workers" min="1" step="1" type="number" inputmode="numeric"></label>
            <label class="registration-debug"><input v-model="debug" type="checkbox"> 调试模式</label>
            <button type="submit" class="registration-start" :disabled="state.creating||confirmingStart||!source||Boolean(launchBlock)"
              :title="launchBlock||undefined">{{ state.creating ? '提交中…' : '开始注册' }}</button>
          </div>
          <p class="registration-hint registration-hint-bar">
            <span v-if="launchHint" id="registration-launch-hint" class="registration-hint-badge" :class="{'registration-warning':launchBlock}" role="status">{{ launchHint }}</span>
            <button v-if="state.metaError" type="button" class="ui-link" data-registration-source-retry @click="owner.ensureMeta(true)">重试</button>
            <span id="registrationEmailSupplyHint" class="registration-supply-note">{{ supplyHint }}</span>
          </p>
        </form>
      </section>

      <RegistrationBatchPanel v-if="launch" :batch="state.batch" :batches="state.batches" :batch-id="state.batchId"
        :refresh-generation="state.batchRefreshGeneration"
        :active="owner.active.value" :loading="state.loading" :error="state.error" :actions="owner.batchActions.value"
        :mutating="Object.keys(state.pendingActions).length > 0" :status-label="statusLabel" :source-label="sourceLabel"
        :driver-label="driverLabel" :read-progress="owner.readBatchProgress" @select="chooseBatch" @refresh="owner.load()" @batch-action="action($event)"
        @retry="action('retry',$event)" @log="owner.openLog" @child="(taskId,runId)=>deps.openTask?.(taskId,runId)"/>
    </section>
    <dialog ref="logDialog" class="registration-dialog registration-log-dialog" aria-labelledby="registration-log-title" @cancel.prevent="owner.closeDetail" @close="owner.closeDetail" @click="logBackdrop">
     <header>
       <div class="registration-dialog-title">
         <h2 id="registration-log-title">任务 #{{state.detail.id}} 日志</h2>
         <template v-if="state.detail.job">
           <span v-if="state.detail.job.email" class="registration-dialog-email" :title="String(state.detail.job.email)">{{state.detail.job.email}}</span>
           <span class="ui-badge registration-status-badge" :class="`ui-badge--${statusTone(state.detail.job)}`">{{statusLabel(state.detail.job.debug_state==='paused'?'debug_paused':state.detail.job.display_status||state.detail.job.status)}}</span>
         </template>
       </div>
       <button type="button" class="ui-button registration-dialog-close" @click="owner.closeDetail">关闭</button>
     </header>
     <div class="registration-dialog-body">
       <p v-if="state.detail.loading" class="registration-dialog-status">加载中…</p>
       <p v-if="state.detail.error" class="registration-dialog-error" role="alert">{{state.detail.error}}</p>
       <DiagnosticPanel v-if="['ready','stale'].includes(state.detail.job?.diagnostic_state)" :diagnostic="state.detail.job.diagnostic" :state="state.detail.job.diagnostic_state" :revision="state.detail.job.diagnostic_revision" :raw="state.detail.job.error_message" @child="(taskId,runId)=>deps.openTask?.(taskId,runId)" />
       <pre class="registration-dialog-log">{{state.detail.log||'（暂无日志）'}}</pre>
       <div v-if="state.detail.debug?.enabled" class="registration-dialog-section">
         <strong>网络调试</strong>
         <div class="registration-dialog-actions">
           <button type="button" class="ui-button" :disabled="state.detail.comparing" @click="compareDebug">与同批成功任务对比</button>
           <a class="ui-link" :href="`/api/jobs/${state.detail.id}/debug/har`" download>下载脱敏 HAR</a>
           <button type="button" class="ui-button ui-button--primary" @click="owner.action(`/api/jobs/${state.detail.id}/debug/release`,{action:'finish'})">结束调试并收口</button>
         </div>
         <pre v-if="state.detail.comparison">{{typeof state.detail.comparison === 'object' ? JSON.stringify(state.detail.comparison, null, 2) : state.detail.comparison}}</pre>
         <p v-if="state.detail.compareError" class="registration-dialog-error" role="alert">{{state.detail.compareError}}</p>
       </div>
       <div v-if="state.detail.diagnostics?.captured" class="registration-dialog-section">
         <strong>失败诊断</strong>
         <a v-if="state.detail.diagnostics.screenshot_url" class="ui-link" :href="String(state.detail.diagnostics.screenshot_url)" target="_blank" rel="noopener">打开失败截图</a>
         <details class="registration-dialog-details"><summary>完整诊断证据</summary><pre>{{ typeof state.detail.diagnostics === 'object' ? JSON.stringify(state.detail.diagnostics, null, 2) : state.detail.diagnostics }}</pre></details>
       </div>
     </div>
    </dialog>
  </div>
</template>
