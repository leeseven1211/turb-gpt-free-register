import {flushPromises,mount} from '@vue/test-utils';
import {afterEach,beforeEach,describe,expect,it,vi} from 'vitest';
import RegistrationPage from './RegistrationPage.vue';
import {createRegistrationApi, type JobProgressResponse, type JobsResponse, type RegistrationApi, type RegistrationJob} from '../../api/registration';
import type {RegistrationHandle} from './contracts';
const wrappers:ReturnType<typeof mount>[]=[];
function setup(initialJobs: {items?: RegistrationJob[]; total?: number} = {
 items:[{id:'9007199254740993',email:'long-address@example.test',email_source:'outlook',status:'failed',error_message:'raw diagnostic details that must remain available only in expansion'}],
 total:125,
}, notify?: (message: string) => void){
 const api:RegistrationApi={
  metadata:vi.fn(async()=>({sources:[{value:'outlook',label:'Outlook',enabled:true}],registration_drivers:[],capabilities:{features:{register:{enabled:true}}}})),
  summary:vi.fn(async()=>({accounts:0})),
  jobs:vi.fn(async()=>initialJobs),
  progress:vi.fn(async(id)=>({ok:true,job:{id,progress:{main_steps:[]}}})),
  create:vi.fn(async()=>({})),action:vi.fn(async()=>({})),log:vi.fn(async()=>({})),debug:vi.fn(async()=>({})),diagnostics:vi.fn(async()=>({})),compare:vi.fn(async()=>({})),
 };
 const wrapper=mount(RegistrationPage,{attachTo:document.body,props:{deps:{api,visible:false,view:'tasks',notify}}});wrappers.push(wrapper);
 (wrapper.vm as unknown as {setVisible(value:boolean):void}).setVisible(true);
 return {wrapper,api};
}
function launchBatch(api: RegistrationApi, id: string, items: RegistrationJob[]) {
  vi.mocked(api.jobs).mockResolvedValue({progress_batch:{batch_id:id,items}});
}
beforeEach(()=>{Object.defineProperty(document,'hidden',{configurable:true,value:false});HTMLDialogElement.prototype.showModal=function(){this.setAttribute('open','');};HTMLDialogElement.prototype.close=function(){this.removeAttribute('open');};vi.spyOn(window,'scrollTo').mockImplementation(()=>{});});
afterEach(()=>{wrappers.splice(0).forEach(w=>w.unmount());document.body.replaceChildren();vi.unstubAllGlobals();});
describe('注册启动与列表退役',()=>{
 it('批次轻量读取保留原查询与回退信号，隐藏后丢弃迟到补读',async()=>{
  const json=(value:unknown)=>new Response(JSON.stringify(value),{headers:{'Content-Type':'application/json'}});
  let finishFallback!: (response:Response)=>void;
  const fallback=new Promise<Response>(resolve=>{finishFallback=resolve;});
  const fetch=vi.fn<typeof globalThis.fetch>(async input=>{
   const path=String(input);
   if(path==='/api/email-sources')return json({sources:[],registration_drivers:[]});
   const url=new URL(path,'http://registration.test');
   if(url.pathname!=='/api/jobs')throw new Error('测试未声明请求 '+path);
   const batchId=url.searchParams.get('progress_batch_id');
   if(batchId==='')return json({progress_batch:null,progress_batches:[]});
   if(batchId==='missing-batch')return json({progress_batch:null,progress_batches:[{batch_id:'next-batch',items:[]}]});
   if(batchId==='next-batch')return fallback;
   throw new Error('测试未声明批次 '+batchId);
  });
  vi.stubGlobal('fetch',fetch);

  const wrapper=mount(RegistrationPage,{attachTo:document.body,props:{deps:{api:createRegistrationApi(),visible:true}}});
  wrappers.push(wrapper);
  const page=wrapper.vm as unknown as Pick<RegistrationHandle,'load'|'setVisible'>;
  const requests=()=>fetch.mock.calls.filter(([url])=>String(url).startsWith('/api/jobs?'));
  await page.load();
  const reading=page.load({page:2,page_size:999,status:'running',email:'历史 +&',progress_batch_id:' missing-batch '});
  await flushPromises();

  const prefix='/api/jobs?paged=1';
  const filters='&page=2&page_size=500&status=running&id=&email=%E5%8E%86%E5%8F%B2+%2B%26&email_source=&proxy=&error=&date_from=&date_to=';
  expect(requests().map(([url])=>url)).toEqual([
   prefix+'&page=1&page_size=20&status=&id=&email=&email_source=&proxy=&error=&date_from=&date_to=&view=batch&progress_batch_id=&refresh_generation=1&progress_detail=0',
   prefix+filters+'&view=batch&progress_batch_id=missing-batch&refresh_generation=2&progress_detail=0',
   prefix+filters+'&view=batch&progress_batch_id=next-batch&refresh_generation=2&progress_detail=0',
  ]);
  const signal=requests()[1]?.[1]?.signal;
  expect(signal).toBeInstanceOf(AbortSignal);
  expect(requests()[2]?.[1]?.signal).toBe(signal);
  expect(signal?.aborted).toBe(false);
  page.setVisible(false);
  expect(signal?.aborted).toBe(true);
  finishFallback(json({progress_batch:{batch_id:'next-batch',items:[{id:7,email:'late@example.test',status:'failed'}]}}));
  await reading;
  await flushPromises();
  expect(wrapper.text()).not.toContain('late@example.test');
  expect(requests()).toHaveLength(3);
 });
 it('旧任务视图输入打开启动页且不再渲染独立任务表',async()=>{
  const {wrapper,api}=setup();await flushPromises();
  expect(wrapper.get('.registration-launch-panel').isVisible()).toBe(true);
  expect(wrapper.find('.registration-tasks').exists()).toBe(false);
  expect(wrapper.find('[placeholder="邮箱验证码"]').exists()).toBe(false);
  expect(wrapper.find('nav[aria-label="注册任务分页"]').exists()).toBe(false);
  expect(vi.mocked(api.jobs).mock.calls.at(-1)?.[0]).toMatchObject({view:'batch',progress_detail:0});
 });
 it('selects manual email mode and shows the server worker count after creation',async()=>{
  const {wrapper,api}=setup();await flushPromises();vi.mocked(api.metadata).mockResolvedValue({manual_mode:true,sources:[],registration_drivers:[],capabilities:{features:{register:{enabled:true}}}});vi.mocked(api.create).mockResolvedValue({submitted:1,workers:2});
  await (wrapper.vm as unknown as {ensureMeta(force?:boolean):Promise<void>}).ensureMeta(true);await flushPromises();
  expect((wrapper.get('.registration-launcher select').element as HTMLSelectElement).value).toBe('manual');
  await wrapper.get('.registration-launcher button').trigger('click');await flushPromises();
  expect(vi.mocked(api.create).mock.calls.at(-1)?.[0]).toMatchObject({email_source:'manual'});expect((wrapper.get('.registration-launcher input[type="number"][step]').element as HTMLInputElement).value).toBe('2');
 });
 it('keeps disabled historical source labels while excluding them from new registration',async()=>{
  const {wrapper,api}=setup();await flushPromises();vi.mocked(api.metadata).mockResolvedValue({sources:[{value:'outlook',label:'Outlook',enabled:true},{value:'email_butler',label:'Email Butler',enabled:false}],registration_drivers:[],capabilities:{features:{register:{enabled:true}}}});
  launchBatch(api,'history',[{id:7,email:'history@example.test',email_source:'email_butler',status:'success'}]);
  await (wrapper.vm as any).ensureMeta(true);await (wrapper.vm as any).load();await flushPromises();
  expect(wrapper.get('.registration-batch-card').text()).toContain('Email Butler');expect(wrapper.get('.registration-launcher select').text()).not.toContain('Email Butler');
 });
 it('routes launch validation warnings to single-arg notify instead of inline receipt',async()=>{
  const notify=vi.fn();
  const {wrapper,api}=setup(undefined,notify);await flushPromises();
  vi.mocked(api.metadata).mockResolvedValue({sources:[{value:'outlook',label:'Outlook',enabled:true}],registration_drivers:[],capabilities:{features:{register:{enabled:true}}}});await (wrapper.vm as any).ensureMeta(true);await flushPromises();
  await wrapper.get('.registration-launcher select').setValue('outlook');
  const [countInput,workersInput]=wrapper.findAll<HTMLInputElement>('.registration-launcher input[type="number"]');
  await countInput!.setValue('0');
  await wrapper.get('.registration-launch-panel form').trigger('submit');
  expect(notify).toHaveBeenLastCalledWith('注册数量必须为有效的正整数');
  await countInput!.setValue('1');
  await workersInput!.setValue('0');
  await wrapper.get('.registration-launch-panel form').trigger('submit');
  expect(notify).toHaveBeenLastCalledWith('并发线程数必须为有效的正整数');
  expect(wrapper.find('.registration-receipt').exists()).toBe(false);
 });
 it('shows the explicit disabled registration reason and prevents a launch click',async()=>{
  const {wrapper,api}=setup();await flushPromises();vi.mocked(api.metadata).mockResolvedValue({sources:[{value:'outlook',label:'Outlook',enabled:true}],registration_drivers:[],capabilities:{features:{register:{enabled:false,reason:'synthetic unavailable'}}}});
  await (wrapper.vm as any).ensureMeta(true);await flushPromises();await wrapper.get('.registration-launcher select').setValue('outlook');const button=wrapper.get('.registration-launcher button');
  expect(button.attributes()).toHaveProperty('disabled');expect(button.attributes('title')).toContain('synthetic unavailable');expect(wrapper.get('.registration-launch').text()).toContain('synthetic unavailable');await button.trigger('click');expect(api.create).not.toHaveBeenCalled();
 });
 it('keeps a selected source when a fresh read returns the same source',async()=>{
  const {wrapper,api}=setup();await flushPromises();
  await wrapper.get('.registration-launcher select').setValue('outlook');
  vi.mocked(api.metadata).mockResolvedValueOnce({sources:[{value:'outlook',label:'Outlook',enabled:true}],registration_drivers:[],capabilities:{features:{register:{enabled:true}}}});
  await (wrapper.vm as any).loadSources();await flushPromises();
  expect((wrapper.get('.registration-launcher select').element as HTMLSelectElement).value).toBe('outlook');
 });
 it('fails closed when metadata omits the register eligibility result',async()=>{
  const {wrapper,api}=setup();await flushPromises();
  vi.mocked(api.metadata).mockResolvedValueOnce({sources:[{value:'outlook',label:'Outlook',enabled:true}],registration_drivers:[]});
  await (wrapper.vm as any).ensureMeta(true);await flushPromises();
  const button=wrapper.get('.registration-launcher button[type="submit"]');
  expect(button.attributes('disabled')).toBeDefined();
  expect(wrapper.get('.registration-launch').text()).toContain('注册资格未确认');
  await button.trigger('click');
  expect(api.create).not.toHaveBeenCalled();
 });
 it('shows a recoverable source read error instead of staying in the loading message',async()=>{
  const {wrapper,api}=setup();await flushPromises();
  vi.mocked(api.metadata).mockRejectedValueOnce(new Error('邮箱来源服务暂不可用'));
  await (wrapper.vm as any).ensureMeta(true);
  await flushPromises();
  expect(wrapper.get('.registration-launch').text()).toContain('邮箱来源服务暂不可用');
  expect(wrapper.get('.registration-launch').text()).not.toContain('正在读取邮箱来源');
  expect(wrapper.get('[data-registration-source-retry]').text()).toContain('重试');
 });
});
