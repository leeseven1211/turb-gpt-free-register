<script setup lang="ts">
import {computed,ref,watch} from 'vue';
import type {DailyRegistrationRow,DailyRegistrationStatsState} from './contracts';
import type {DailyRegistrationQuery,RecentDataDays} from '../../api/dashboard';

const props=defineProps<{
 state:DailyRegistrationStatsState;
}>();
type RangeMode='3'|'7'|'30'|'custom';
const mode=ref<RangeMode>(props.state.requestedRange
 ? props.state.requestedRange.recentDataDays!==undefined?String(props.state.requestedRange.recentDataDays) as RangeMode:'custom'
 : props.state.data?.recent_data_days?String(props.state.data.recent_data_days) as RangeMode:'3');
const customFrom=ref('');
const customTo=ref('');
const selectedDate=ref('');
const rows=computed(()=>Array.isArray(props.state.data?.rows)?props.state.data!.rows!:[]);
const dataRange=computed(()=>({
 from:props.state.data?.date_from||rows.value[0]?.date||'',
 to:props.state.data?.date_to||rows.value[rows.value.length-1]?.date||'',
}));
const rangeLabel=computed(()=>{
 if(!dataRange.value.from||!dataRange.value.to)return props.state.data?'暂无有账号数据的日期':'日期范围待返回';
 const range=`${dataRange.value.from} 至 ${dataRange.value.to}`;
 if(!props.state.data?.recent_data_days)return range;
 const count=props.state.data.data_day_count??chartRows.value.length;
 return `${range} · 实际 ${count} 个有数据日`;
});
const cohortLabel=computed(()=>props.state.data?.cohort_basis_label||'按账号首次入库日期统计');
const updatedLabel=computed(()=>props.state.updatedAt
 ? `更新于 ${new Date(props.state.updatedAt).toLocaleString('zh-CN',{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false,timeZone:'Asia/Shanghai'})}`
 : props.state.loading?'正在读取…':'尚未读取');
const errorLabel=computed(()=>props.state.error&&props.state.data?`${props.state.error}，当前仍显示上次成功的统计。`:props.state.error);
const presenceKinds=[
 {key:'eligible',label:'有优惠',color:'#5b5ce2'},
 {key:'none',label:'无优惠',color:'#8b95a7'},
 {key:'unknown',label:'待确认',color:'#c9a45c'},
] as const;

interface ChartSegment {key:string;label:string;color:string;count:number;percent:number}
interface ChartRow {row:DailyRegistrationRow;index:number;total:number|null;segments:ChartSegment[];share:number|null}

function knownNumber(value:unknown):number|null{
 if(value===null||value===undefined)return null;
 const parsed=Number(value);return Number.isFinite(parsed)?parsed:null;
}
function display(value:unknown):string{
 const parsed=knownNumber(value);return parsed===null?'—':new Intl.NumberFormat('zh-CN').format(parsed);
}
function shareLabel(value:number|null):string{
 if(value===null)return '—';
 if(value>0&&value<0.01)return '<0.01%';
 return `${new Intl.NumberFormat('zh-CN',{maximumFractionDigits:2}).format(value)}%`;
}
function presenceCounts(values:unknown,total:number|null){
 if(!values||typeof values!=='object'||total===null||total<0)return null;
 const record=values as Record<string,unknown>;
 const counts=presenceKinds.map(kind=>knownNumber(record[kind.key]));
 if(counts.some(value=>value===null||value<0)||counts.reduce<number>((sum,value)=>sum+(value??0),0)!==total)return null;
 return presenceKinds.map((kind,index)=>({...kind,count:counts[index]!}));
}
function presence(row:DailyRegistrationRow){return presenceCounts(row.promotion_presence,knownNumber(row.accounts_total));}
function barHeight(total:number|null):number{return Math.max(0,Math.min(100,(total??0)/axisMax.value*100));}
function barAria(item:ChartRow):string{
 const parts=[`${item.row.date}，账号总数 ${display(item.total)}`];
 if(item.segments.length){
  parts.push(...item.segments.map(segment=>`${segment.label} ${display(segment.count)} 个，占比 ${shareLabel(segment.percent)}`));
  parts.push(`优惠占比 ${shareLabel(item.share)}`);
 }else{
  parts.push('优惠数据待查');
 }
 parts.push('点击选择日期');
 return parts.join('，');
}

function hasChartData(row:DailyRegistrationRow):boolean{
 const total=knownNumber(row.accounts_total);
 return total!==null&&total>0;
}
const chartRows=computed<ChartRow[]>(()=>rows.value.filter(hasChartData).map((row,index)=>{
 const total=knownNumber(row.accounts_total);
 const values=presence(row);
 const segments=values&&total!==null&&total>0
  ? values.map(item=>({...item,percent:item.count/total*100}))
  : [];
 const eligible=segments.find(item=>item.key==='eligible')?.count??null;
 const share=eligible!==null&&total?eligible/total*100:null;
 return {row,index,total,segments,share};
}));
const maxTotal=computed(()=>Math.max(0,...chartRows.value.map(item=>item.total??0)));
const axisStep=computed(()=>Math.max(1,Math.ceil(maxTotal.value/4)));
const axisMax=computed(()=>axisStep.value*4);
const axisTicks=computed(()=>[4,3,2,1,0].map(value=>value*axisStep.value));
const shareTicks=[100,75,50,25,0] as const;
const shareMarkers=computed(()=>chartRows.value.flatMap(item=>{
 if(item.share===null||!chartRows.value.length)return [];
 return [{
  date:item.row.date,
  share:item.share,
  left:(item.index+0.5)/chartRows.value.length*100,
  top:100-item.share,
 }];
}));
const lineSegments=computed(()=>{
 const groups:Array<Array<{left:number;top:number}>>=[];
 let current:Array<{left:number;top:number}>=[];
 for(const item of chartRows.value){
  if(item.share===null||!chartRows.value.length){
   if(current.length)groups.push(current);
   current=[];
   continue;
  }
  current.push({left:(item.index+0.5)/chartRows.value.length*100,top:100-item.share});
 }
 if(current.length)groups.push(current);
 return groups.filter(group=>group.length>1).map(group=>group.map(point=>`${point.left},${point.top}`).join(' '));
});
const activeKinds=computed(()=>{
 const totals=new Map<string,number>();
 for(const item of chartRows.value){
  for(const segment of item.segments)totals.set(segment.key,(totals.get(segment.key)||0)+segment.count);
 }
 return presenceKinds.filter(kind=>(totals.get(kind.key)||0)>0);
});
const showShareLegend=computed(()=>shareMarkers.value.length>0);
const hiddenDataDays=computed(()=>rows.value.length-chartRows.value.length);
const summary=computed(()=>{
 const value=props.state.data?.summary;
 if(!value)return null;
 const total=knownNumber(value.accounts_total);
 const values=presenceCounts(value.promotion_presence,total);
 const eligible=values?.find(item=>item.key==='eligible')?.count??null;
 return {total,values,share:eligible!==null&&total?eligible/total*100:null};
});
function selectDate(date:string){selectedDate.value=date;}
function moveDate(event:KeyboardEvent,index:number){
 const items=chartRows.value;
 let next=index;
 if(event.key==='ArrowRight')next=Math.min(items.length-1,index+1);
 else if(event.key==='ArrowLeft')next=Math.max(0,index-1);
 else if(event.key==='Home')next=0;
 else if(event.key==='End')next=items.length-1;
 else return;
 event.preventDefault();const row=items[next]?.row;if(!row)return;
 selectDate(row.date);
 const buttons=(event.currentTarget as HTMLElement).parentElement?.querySelectorAll<HTMLButtonElement>('[data-daily-bar]');
 buttons?.[next]?.focus({preventScroll:true});buttons?.[next]?.scrollIntoView?.({block:'nearest',inline:'nearest'});
}
function choosePreset(value:Exclude<RangeMode,'custom'>){mode.value=value;void props.state.load({recentDataDays:Number(value) as RecentDataDays});}
function chooseCustom(){mode.value='custom';customFrom.value=props.state.displayedRange?.from||dataRange.value.from;customTo.value=props.state.displayedRange?.to||dataRange.value.to;}
function applyCustom(){if(mode.value==='custom'&&customFrom.value&&customTo.value&&customFrom.value<=customTo.value)void props.state.load({from:customFrom.value,to:customTo.value});}
watch(()=>props.state.requestedRange,(query:DailyRegistrationQuery|null)=>{
 if(query)mode.value=query.recentDataDays!==undefined?String(query.recentDataDays) as RangeMode:'custom';
});
watch(chartRows,value=>{if(!value.some(item=>item.row.date===selectedDate.value))selectedDate.value=value[0]?.row.date||'';},{immediate:true});
</script>

<template>
 <section class="daily-stats" aria-labelledby="daily-registration-title">
  <header class="daily-stats-head">
   <div><h2 id="daily-registration-title">每日账号注册与优惠</h2><p>北京时间 · {{cohortLabel}} · 包含归档账号</p></div>
   <div class="daily-stats-meta"><span data-daily-range>{{rangeLabel}}</span><span>{{updatedLabel}}</span></div>
  </header>
  <div class="daily-stats-controls" role="group" aria-label="统计日期范围">
   <button v-for="days in ['3','7','30'] as const" :key="days" type="button" :data-daily-range-3="days==='3'?'':undefined" :data-daily-range-7="days==='7'?'':undefined" :data-daily-range-30="days==='30'?'':undefined" :class="{active:mode===days}" :aria-pressed="mode===days" @click="choosePreset(days)">最近 {{days}} 个有数据日</button>
   <button type="button" data-daily-range-custom :class="{active:mode==='custom'}" :aria-pressed="mode==='custom'" @click="chooseCustom">自定义</button>
   <template v-if="mode==='custom'"><label>开始日期<input v-model="customFrom" aria-label="开始日期" type="date" @change="applyCustom"></label><label>结束日期<input v-model="customTo" aria-label="结束日期" type="date" @change="applyCustom"></label></template>
  </div>
  <div v-if="state.error" class="daily-stats-error" data-daily-error role="alert"><span>{{errorLabel}}</span><button type="button" data-daily-retry :disabled="state.loading" @click="state.load()">重试</button></div>
  <div v-if="state.data&&!state.scopeCurrent" class="daily-stats-stale" data-daily-stale role="status">{{state.loading?'正在读取新日期范围，当前仍显示上一成功范围。':'新日期范围读取失败，当前仍显示上一成功范围，请重试。'}}</div>
  <div v-if="state.loading&&!state.data" class="daily-stats-loading" aria-live="polite">正在读取每日账号与优惠统计…</div>
  <template v-else-if="state.data">
   <div v-if="chartRows.length" class="daily-chart-card">
    <div class="daily-section-heading">
     <div><h3 id="daily-combined-title">每日账号数与优惠占比</h3><p class="daily-chart-note"><span>柱形：账号数<template v-if="activeKinds.length">（按优惠拆分）</template></span><span v-if="showShareLegend">柱顶：账号数 / 优惠占比</span><span v-else>柱顶：账号数</span><span v-if="showShareLegend">折线：优惠占比</span><span v-if="showShareLegend">占比 = 有优惠 ÷ 总账号</span><span v-if="hiddenDataDays>0">仅显示有账号的日期</span></p></div>
     <div v-if="activeKinds.length||showShareLegend" class="daily-legend" aria-label="图例">
      <span v-for="kind in activeKinds" :key="kind.key"><i :style="{background:kind.color}"></i>{{kind.label}}</span>
      <span v-if="showShareLegend"><i class="is-line"></i>优惠占比</span>
     </div>
    </div>
    <div class="daily-combo-chart" :class="{'has-share':showShareLegend}" role="group" aria-label="每日账号数与优惠占比组合图">
     <div class="daily-chart-axis daily-chart-axis--left" data-daily-axis><span>账号数</span><div aria-hidden="true"><span v-for="tick in axisTicks" :key="tick" data-daily-axis-tick>{{display(tick)}}</span></div></div>
     <div class="daily-chart-scroll">
      <div class="daily-quantity-plot" :style="{gridTemplateColumns:`repeat(${chartRows.length},minmax(80px,1fr))`,minWidth:`${chartRows.length*80}px`}">
       <div class="daily-chart-grid" aria-hidden="true"><i v-for="tick in axisTicks" :key="tick"></i></div>
       <div v-if="showShareLegend" class="daily-share-overlay" aria-hidden="true">
        <svg viewBox="0 0 100 100" preserveAspectRatio="none">
         <template v-for="(points,index) in lineSegments" :key="index">
          <polyline class="daily-share-line-halo" :points="points" vector-effect="non-scaling-stroke"/>
          <polyline class="daily-share-line" :points="points" vector-effect="non-scaling-stroke"/>
         </template>
        </svg>
        <i v-for="point in shareMarkers" :key="point.date" :data-daily-share-point="point.date" class="daily-share-dot" :style="{left:`${point.left}%`,top:`${point.top}%`}" :title="`${point.date} 有优惠 ${shareLabel(point.share)}`"></i>
       </div>
       <button v-for="(item,index) in chartRows" :key="item.row.date" type="button" class="daily-bar-column" :class="{selected:item.row.date===selectedDate,'is-empty':item.total===0}" :data-daily-bar="item.row.date" :aria-label="barAria(item)" :title="barAria(item)" :aria-pressed="item.row.date===selectedDate" :tabindex="item.row.date===selectedDate?0:-1" @click="selectDate(item.row.date)" @focus="selectDate(item.row.date)" @keydown="moveDate($event,index)">
        <span class="daily-bar-head">
         <strong data-daily-account-total>{{display(item.total)}}</strong>
         <em v-if="item.total===0" class="is-empty">无账号</em>
         <em v-else-if="item.share!==null" data-daily-share-label>{{shareLabel(item.share)}}</em>
         <em v-else class="is-pending">待确认</em>
        </span>
        <span class="daily-quantity-track" aria-hidden="true">
         <span v-if="item.segments.length" class="daily-stack" data-daily-quantity :style="{height:`${barHeight(item.total)}%`}">
          <i v-for="segment in item.segments.filter(segment=>segment.count>0)" :key="segment.key" :data-daily-segment="segment.key" :style="{height:`${segment.percent}%`,backgroundColor:segment.color}"></i>
         </span>
         <span v-else class="daily-stack daily-stack--neutral" data-daily-quantity data-daily-neutral :style="{height:`${barHeight(item.total)}%`}"></span>
        </span>
        <span class="daily-date-label">{{item.row.date.slice(5)}}</span>
       </button>
      </div>
     </div>
     <div v-if="showShareLegend" class="daily-chart-axis daily-chart-axis--right" data-daily-share-axis><span>优惠占比</span><div aria-hidden="true"><span v-for="tick in shareTicks" :key="tick">{{tick}}%</span></div></div>
    </div>
    <p v-if="chartRows.length>3" class="daily-scroll-hint">左右滑动查看全部日期</p>
   </div>
   <p v-else class="daily-stats-empty">所选日期暂无账号统计。</p>
   <div v-if="summary" class="daily-stats-summary" data-daily-summary>
    <strong>区间汇总</strong>
    <span v-if="summary.values">账号 {{display(summary.total)}} · 有优惠 {{display(summary.values[0]?.count)}}（{{shareLabel(summary.share)}}） · 无优惠 {{display(summary.values[1]?.count)}} · 待确认 {{display(summary.values[2]?.count)}}</span>
    <span v-else>账号 {{display(summary.total)}} · 优惠数据待查</span>
   </div>
  </template>
 </section>
</template>

<style scoped>
.daily-stats{--daily-purple:#5b5ce2;--daily-line:#0b7f7d;--daily-muted:#647086;--daily-plot-height:180px;--daily-header-height:24px;display:flex;flex-direction:column;gap:12px;min-width:0;padding:16px;border:1px solid #e6e9f0;border-radius:14px;background:#fff;box-shadow:0 1px 2px #10182808;color:#172033}
.daily-stats-head,.daily-stats-meta,.daily-stats-controls,.daily-section-heading,.daily-stats-error,.daily-stats-summary{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;min-width:0}
.daily-stats-head h2{margin:0;font-size:17px;line-height:1.4;font-weight:700}.daily-stats-head p,.daily-section-heading p{margin:4px 0 0;color:var(--daily-muted);font-size:12px;line-height:1.6}.daily-stats-meta{justify-content:flex-start;color:var(--daily-muted);font-size:11.5px;font-variant-numeric:tabular-nums}.daily-stats-controls{justify-content:flex-start;gap:7px}
.daily-stats-controls button,.daily-stats-controls input{min-height:34px;border:1px solid #dfe3eb;border-radius:7px;background:#fff;color:#475569;font:inherit;font-size:12px}.daily-stats-controls button{padding:0 11px;cursor:pointer}.daily-stats-controls button.active{border-color:var(--daily-purple);background:#eef0ff;color:#4f51be;font-weight:650}.daily-stats-controls label{display:flex;align-items:center;gap:6px;color:var(--daily-muted);font-size:12px}.daily-stats-controls input{padding:0 8px;max-width:100%;min-width:0}
.daily-stats button:focus-visible,.daily-stats input:focus-visible{outline:2px solid var(--daily-purple);outline-offset:2px}.daily-stats-error{padding:9px 11px;border:1px solid #efc2c7;border-radius:8px;background:#fff7f8;color:#9f2f39;font-size:12px}.daily-stats-error button{min-height:30px;padding:0 10px;border:1px solid #b03a44;border-radius:6px;background:#fff;color:#9f2f39;font:inherit;cursor:pointer}.daily-stats-stale{padding:9px 11px;border:1px solid #f0cf9b;border-radius:8px;background:#fff9ed;color:#8a5a12;font-size:12px;line-height:1.5}.daily-stats-loading,.daily-stats-empty{padding:20px;color:var(--daily-muted);font-size:12px;text-align:center}
.daily-chart-card{display:flex;flex-direction:column;gap:12px;min-width:0;padding-top:12px;border-top:1px solid #edf0f5}.daily-section-heading{align-items:flex-start;flex-direction:row;justify-content:space-between;gap:8px 16px}.daily-section-heading h3{margin:0;font-size:13px;line-height:1.5;font-weight:650}.daily-section-heading p{margin:0}.daily-chart-note{display:flex;flex-wrap:wrap;gap:2px 10px}.daily-chart-note span{white-space:nowrap}
.daily-legend{display:flex;align-items:center;gap:6px 12px;flex-wrap:wrap;color:#475569;font-size:11.5px}.daily-legend span{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}.daily-legend i{width:9px;height:9px;border-radius:2px;flex:none}.daily-legend i.is-line{width:16px;height:0;border-top:2px solid var(--daily-line);border-radius:0;background:none}
.daily-combo-chart{display:grid;grid-template-columns:auto minmax(0,1fr);gap:10px;min-width:0}.daily-combo-chart.has-share{grid-template-columns:auto minmax(0,1fr) auto}.daily-chart-axis{display:grid;grid-template-rows:var(--daily-header-height) var(--daily-plot-height) 28px;color:var(--daily-muted);font-size:11px;font-variant-numeric:tabular-nums}.daily-chart-axis>span{white-space:nowrap}.daily-chart-axis>div{display:flex;flex-direction:column;justify-content:space-between;align-items:flex-end}.daily-chart-axis--right>div{align-items:flex-start}.daily-chart-axis--left>div span,.daily-chart-axis--right>div span{line-height:1;transform:translateY(-50%)}.daily-chart-axis>div span:last-child{transform:translateY(50%)}
.daily-chart-scroll{min-width:0;overflow-x:auto;overscroll-behavior-x:contain;scrollbar-width:thin;padding-bottom:3px}.daily-quantity-plot{position:relative;display:grid}.daily-chart-grid{position:absolute;inset:var(--daily-header-height) 0 28px;display:flex;flex-direction:column;justify-content:space-between;pointer-events:none}.daily-chart-grid i{height:0;border-top:1px dashed #edf0f5}.daily-chart-grid i:last-child{border-top:1px solid #dfe3eb}
.daily-share-overlay{position:absolute;inset:var(--daily-header-height) 0 28px;pointer-events:none;z-index:2}.daily-share-overlay svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}.daily-share-overlay polyline{fill:none;stroke:var(--daily-line);stroke-width:2;stroke-linejoin:round;stroke-linecap:round}.daily-share-overlay polyline.daily-share-line-halo{stroke:#fff;stroke-width:4}.daily-share-dot{position:absolute;width:9px;height:9px;border-radius:50%;background:var(--daily-line);border:2px solid #fff;transform:translate(-50%,-50%);box-shadow:0 0 0 1px #f2994a55}
.daily-bar-column{position:relative;display:grid;grid-template-rows:var(--daily-header-height) var(--daily-plot-height) 28px;justify-items:center;min-width:0;padding:0 5px;border:0;border-radius:6px;background:transparent;color:var(--daily-muted);font:inherit;cursor:pointer;z-index:1}.daily-bar-column:hover{background:#f8f9fd}.daily-bar-column.selected{background:transparent}.daily-bar-column.selected .daily-date-label{color:var(--daily-purple);font-weight:700}.daily-bar-column.is-empty::after{content:'';position:absolute;bottom:28px;left:50%;width:1px;height:calc(var(--daily-plot-height) - 10px);border-left:1px dashed #dfe3eb;pointer-events:none}.daily-bar-head{display:flex;align-items:baseline;justify-content:center;gap:4px;min-width:0;font-variant-numeric:tabular-nums}.daily-bar-head strong{font-size:14px;font-weight:700;color:#172033}.daily-bar-head em{font-style:normal;font-size:11.5px;font-weight:700;line-height:1.3}.daily-bar-head em[data-daily-share-label]{padding:1px 5px;border-radius:4px;background:#d9f2f0;color:#08605e}.daily-bar-head em.is-pending,.daily-bar-head em.is-empty{padding:0;background:none;color:#98a2b3;font-weight:500}.daily-quantity-track{display:flex;align-items:flex-end;justify-content:center;width:100%;height:100%}.daily-stack{display:flex;flex-direction:column-reverse;width:36px;max-width:65%;overflow:hidden;border-radius:4px 4px 0 0}.daily-stack i{display:block;width:100%;flex:none}.daily-stack--neutral{background:#cbd5e1}.daily-date-label{align-self:center;color:#475569;font-size:11.5px;font-variant-numeric:tabular-nums}
.daily-scroll-hint{display:none;margin:0;color:var(--daily-muted);font-size:11px;text-align:center}.daily-stats-summary{justify-content:flex-start;padding-top:10px;border-top:1px solid #edf0f5}.daily-stats-summary strong{font-size:12px;font-variant-numeric:tabular-nums}.daily-stats-summary span{font-size:12px;color:var(--daily-muted);line-height:1.6}.daily-stats button:disabled{border-color:#dfe3eb;background:#f5f6f8;color:#9aa3b2;cursor:not-allowed}
/* 列数多时桌面也可能只有 80px，标题分行后与坐标轴共用同一高度。 */
.daily-stats {--daily-header-height:48px}
.daily-bar-head {flex-direction:column;align-items:center;justify-content:center;gap:2px;white-space:nowrap}
.daily-bar-head strong {font-size:13px;line-height:18px}
.daily-bar-head em {font-size:11px}
@media(max-width:900px){.daily-stats{--daily-plot-height:160px}.daily-combo-chart{gap:8px}.daily-scroll-hint{display:block}}
@media(max-width:620px){.daily-stats{padding:14px}.daily-stats-meta{width:100%;font-size:11px}.daily-section-heading{flex-direction:column}.daily-legend{gap:4px 10px}.daily-stats-controls label{max-width:100%}.daily-combo-chart{grid-template-columns:auto minmax(0,1fr) auto;gap:6px}}
@media(pointer:coarse){.daily-stats-controls button,.daily-stats-controls input{min-height:44px}.daily-stats-controls input{font-size:16px}}
@media(prefers-reduced-motion:reduce){.daily-stats *{transition:none!important}}
</style>
