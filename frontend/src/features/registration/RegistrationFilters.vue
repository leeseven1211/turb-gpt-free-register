<script setup lang="ts">
import {computed,ref,useId} from 'vue';
import FilterPopover from '../../components/FilterPopover.vue';
type RegistrationFilterKey='id'|'email'|'email_source'|'status'|'proxy'|'error'|'date_from'|'date_to';
const labels:Record<RegistrationFilterKey,string>={id:'ID',email:'邮箱',email_source:'邮箱来源',status:'状态',proxy:'代理',error:'错误',date_from:'开始日期',date_to:'截止日期'};
const props=defineProps<{column?:RegistrationFilterKey;values:Record<RegistrationFilterKey,string>;sources:{value:string;label?:string}[];open:boolean}>();
const emit=defineEmits<{'update:open':[boolean];change:[RegistrationFilterKey,string]}>();
const selected=ref<RegistrationFilterKey>('email'),radioName=useId(),current=computed(()=>props.column||selected.value),value=computed(()=>props.values[current.value]);
const statusOptions=computed(()=>[...new Set(['pending','running','stopping','success','partial_success','failed','stopped','cancelled','interrupted','request_unknown','attention_required',...(props.values.status?[props.values.status]:[])])]);
const statusLabel=(key:string)=>({pending:'排队中',running:'运行中',stopping:'停止中',success:'成功',partial_success:'部分成功',failed:'失败',stopped:'已停止',cancelled:'已取消',interrupted:'执行中断',request_unknown:'待核对',attention_required:'待核对'} as Record<string,string>)[key]||key;
const options=computed(()=>current.value==='email_source'
  ?[{value:'',label:'全部邮箱来源'},...props.sources.map(source=>({value:source.value,label:source.label||source.value}))]
  :current.value==='status'
    ?[{value:'',label:'全部状态'},...statusOptions.value.map(status=>({value:status,label:statusLabel(status)}))]
    :[]);
function change(value:string){emit('change',current.value,value);}
function choose(next:string,event:MouseEvent){if(event.detail<=0)return;change(next);emit('update:open',false);}
function clear(){change('');emit('update:open',false);}
</script>
<template>
 <FilterPopover :label="column?labels[column]:'注册任务'" :trigger-label="column?labels[column]:'筛选'" :active="column?Boolean(values[column]):Object.values(values).some(Boolean)" :summary="value" :open="open" @update:open="emit('update:open',$event)">
  <div class="registration-filter-fields">
   <label v-if="!column">筛选列<select v-model="selected" aria-label="选择注册任务筛选列"><option v-for="(label,key) in labels" :key="key" :value="key">{{label}}</option></select></label>
   <div v-if="current==='email_source'||current==='status'" class="registration-filter-group">
    <span class="registration-filter-label">{{labels[current]}}</span>
    <div class="list-filter-options" role="radiogroup" :aria-label="`筛选${labels[current]}值`">
     <label v-for="option in options" :key="option.value" class="list-filter-option">
      <input type="radio" :name="`${radioName}-${current}`" :value="option.value" :checked="value===option.value" @change="change(option.value)" @click="choose(option.value,$event)">
      <span>{{option.label}}</span>
     </label>
    </div>
   </div>
   <label v-else>{{labels[current]}}
    <input :type="current.startsWith('date_')?'date':'search'" :value="value" :aria-label="`筛选${labels[current]}值`" @change="change(($event.target as HTMLInputElement).value)" @keydown.enter.prevent="change(($event.target as HTMLInputElement).value);emit('update:open',false)">
   </label>
   <div class="list-filter-actions"><button type="button" :disabled="!value" @click="clear">清除此列</button><button type="button" class="list-filter-primary" @click="emit('update:open',false)">完成</button></div>
  </div>
 </FilterPopover>
</template>
<style scoped>
.registration-filter-fields,.registration-filter-fields label,.registration-filter-group{display:flex;flex-direction:column;gap:8px}.registration-filter-fields{gap:12px}.registration-filter-label{font-weight:500}
</style>
