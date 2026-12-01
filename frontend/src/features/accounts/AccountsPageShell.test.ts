import {flushPromises,mount} from '@vue/test-utils';
import {afterEach,beforeEach,expect,it,vi} from 'vitest';
import AccountsPageShell from './AccountsPageShell.vue';
import {deferred,presentation,readApi,realAdapter} from './uiTestSupport';
import {createAccountActions} from './actions';
import {teamsApi} from '../../api/teams';
import type {AccountQueuedDependencies} from './queuedActions';
import type {AccountInspectionDependencies} from './useAccountInspection';

function c2aDependencies(){return{request:vi.fn(),notify:vi.fn(),refreshAccounts:vi.fn(),openTasks:vi.fn()};}
function emailChangeDependencies(){return{request:vi.fn(async()=>({sources:[{value:'outlook',label:'Outlook',enabled:true}]})),notify:vi.fn(),refreshAccounts:vi.fn(),openTasks:vi.fn(),syncModalScrollLock:vi.fn()};}
function inspectionDependencies():AccountInspectionDependencies{return{request:vi.fn(async()=>({items:[],total:0})),notify:vi.fn(),operationWorkers:()=>4,randomUUID:()=> 'inspection-key',refreshAccounts:vi.fn(),refreshSummary:vi.fn(),openTask:vi.fn(),openTasks:vi.fn(),formatDateTime:String};}

let wrapper:ReturnType<typeof mount>;
beforeEach(()=>{
  document.body.innerHTML='<div id="accountRegistrationReceiptHost"></div><div id="accountDetailHost"></div><div id="accountEmailChangeHost"></div><div id="accountC2aConfirmHost"></div><div id="accountC2aReceiptHost"></div>';
  Object.defineProperty(document,'hidden',{configurable:true,value:false});
  vi.stubGlobal('ResizeObserver',class{observe(){}unobserve(){}disconnect(){}});
  vi.stubGlobal('matchMedia',()=>({matches:false,addEventListener(){},removeEventListener(){}}));
  HTMLDialogElement.prototype.showModal=function(){this.open=true;};
  HTMLDialogElement.prototype.close=function(){this.open=false;this.dispatchEvent(new Event('close'));};
});
it('toolbar keeps in-flight downloads disabled across list refresh and applies capability changes without a second handler',async()=>{
  const {api}=readApi(),response=deferred<unknown>(),request=vi.fn(()=>response.promise),legacy=vi.fn();
  const actions=createAccountActions({request,notify:vi.fn(),confirm:()=>true,clipboard:vi.fn(),downloadBlob:vi.fn(),downloadUrl:vi.fn(),now:()=>new Date(),schedule:()=>1,reloadCodex:vi.fn()});
  wrapper=mount(AccountsPageShell,{attachTo:document.body,props:{adapter:realAdapter(),api,presentation,
    callbacks:{invoke:legacy,openDetail:vi.fn()},detailApi:{roxyProfile:vi.fn()},detailPresentation:{renderBody:()=>'',sourceLabel:()=>''},syncModalScrollLock:vi.fn(),
    initialCapabilities:{},
    c2aDependencies:c2aDependencies(),emailChangeDependencies:emailChangeDependencies(),inspectionDependencies:inspectionDependencies(),actions}});
  const vm=wrapper.vm as unknown as InstanceType<typeof AccountsPageShell>;
  vm.setVisible(true);await flushPromises();
  await wrapper.get<HTMLInputElement>('.account-row-check').setValue(true);await flushPromises();
  const button=document.querySelector<HTMLButtonElement>('#btnDownloadSelectedSessionsV2')!;
  expect(button.disabled).toBe(false);button.click();await flushPromises();
  expect(request).toHaveBeenCalledOnce();expect(button.disabled).toBe(true);
  vm.setPage(2);await flushPromises();
  await wrapper.get<HTMLInputElement>('.account-row-check').setValue(true);await flushPromises();
  expect(button.disabled).toBe(true);button.click();expect(request).toHaveBeenCalledOnce();
  response.resolve({download_url:'/synthetic.zip',added_count:1,skipped_count:0});await flushPromises();
  expect(button.disabled).toBe(false);
  vm.setCapabilities({live_check:{enabled:false,reason:'未配置'}});await flushPromises();
  const live=document.querySelector<HTMLButtonElement>('#btnCheckSelectedLiveV2')!;
  expect(live.getAttribute('aria-disabled')).toBe('true');expect(live.title).toContain('未配置');
  live.click();await flushPromises();expect(legacy).not.toHaveBeenCalled();
  vm.setToolbarBusyLabel('archiveSelectedAccounts','归档中…');await flushPromises();
  expect(document.querySelector('#btnArchiveSelectedAccountsV2')?.textContent).toBe('归档中…');
  vm.setArchived(true);await flushPromises();
  vm.setToolbarBusyLabel('archiveSelectedAccounts');await flushPromises();
  expect(document.querySelector('#btnArchiveSelectedAccountsV2')?.textContent).toBe('恢复选中');
  vm.setAccountView('plus');await flushPromises();
  expect(wrapper.get('#btnArchiveSelectedAccountsV2').text()).toBe('归档选中');
  expect(wrapper.get('#btnRestoreSelectedAccountsV2').text()).toBe('解除选中归档');
  vm.setAccountView('team');await flushPromises();
  expect(wrapper.get('#btnArchiveSelectedAccountsV2').text()).toBe('归档选中');
  const teamRestore=wrapper.get<HTMLButtonElement>('#btnRestoreSelectedAccountsV2');
  expect(teamRestore.element.disabled).toBe(true);
  await wrapper.get<HTMLInputElement>('.account-row-check').setValue(true);
  vm.setPage(2);await flushPromises();
  await wrapper.get<HTMLInputElement>('.account-row-check').setValue(true);
  await teamRestore.trigger('click');
  expect(legacy).toHaveBeenCalledWith('restoreSelectedAccounts',expect.objectContaining({
    accountIds:['1','2'],querySnapshot:expect.objectContaining({archived:'all',team_scope:'team'}),
  }),teamRestore.element);
  vm.setAccountView('active');await flushPromises();
  expect(wrapper.find('#btnRestoreSelectedAccountsV2').exists()).toBe(false);
});
afterEach(()=>{wrapper?.unmount();document.body.replaceChildren();vi.restoreAllMocks();vi.unstubAllGlobals();});
it('账号全部导入成功时向页面通知保留成功类型',async()=>{
  const {api}=readApi(),notify=vi.fn();
  api.importAccounts=vi.fn(async()=>({ok:true as const,imported_count:1,duplicate_count:0,invalid_count:0,rows:[]}));
  vi.spyOn(window,'scrollTo').mockImplementation(()=>{});
  wrapper=mount(AccountsPageShell,{attachTo:document.body,props:{adapter:realAdapter(),api,presentation,
    callbacks:{invoke:vi.fn(),openDetail:vi.fn(),notify},detailApi:{roxyProfile:vi.fn()},
    detailPresentation:{renderBody:()=>'',sourceLabel:()=>''},syncModalScrollLock:vi.fn(),initialCapabilities:{},
    c2aDependencies:c2aDependencies(),emailChangeDependencies:emailChangeDependencies(),inspectionDependencies:inspectionDependencies(),
    actions:{isSupported:()=>false,isPending:()=>false,invoke:vi.fn(),setVisible:vi.fn(),dispose:vi.fn()}}});
  (wrapper.vm as unknown as InstanceType<typeof AccountsPageShell>).setVisible(true);
  await flushPromises();
  await wrapper.get('#btnOpenAccountImport').trigger('click');
  await wrapper.get('textarea[aria-label="账号内容"]').setValue('a@example.test----pw----key');
  await wrapper.get('#btnSubmitAccountImport').trigger('click');
  await flushPromises();
  expect(notify).toHaveBeenCalledExactlyOnceWith('账号导入完成：新增 1 个，跳过 0 个，无效 0 行',{tone:'success'});
});
it('list and legacy facade share one Vue drawer while page changes preserve its frozen identity',async()=>{
  const {api}=readApi();
  const roxyProfile=vi.fn(async()=>({ok:true as const,profile_id:'p1',window_name:'窗口'}));
  const oldOpen=vi.fn(),notify=vi.fn(),lock=vi.fn();
  wrapper=mount(AccountsPageShell,{attachTo:document.body,props:{adapter:realAdapter(),api,presentation,
    callbacks:{invoke:vi.fn(),openDetail:oldOpen,notify},detailApi:{roxyProfile},
    detailPresentation:{renderBody:row=>`<p>${row.email}</p>`,sourceLabel:()=>''},syncModalScrollLock:lock,
    initialCapabilities:{},c2aDependencies:c2aDependencies(),emailChangeDependencies:emailChangeDependencies(),inspectionDependencies:inspectionDependencies(),actions:{isSupported:()=>false,isPending:()=>false,invoke:vi.fn(),setVisible:vi.fn(),dispose:vi.fn()}}});
  const vm=wrapper.vm as unknown as InstanceType<typeof AccountsPageShell>;
  vm.setVisible(true);await flushPromises();
  const trigger=wrapper.get<HTMLButtonElement>('[data-account-detail-id="1"]');
  await trigger.trigger('click');await flushPromises();
  expect(document.querySelectorAll('#accountDetailDrawer')).toHaveLength(1);
  expect(document.getElementById('accountDetailTitle')?.textContent).toBe('account-1@example.test');
  expect(oldOpen).not.toHaveBeenCalled();expect(roxyProfile).toHaveBeenCalledTimes(1);
  vm.setPage(2);await flushPromises();
  expect(wrapper.text()).toContain('account-2@example.test');
  expect(document.getElementById('accountDetailTitle')?.textContent).toBe('account-1@example.test');
  vm.closeDetail(false);await flushPromises();
  expect(document.getElementById('accountDetailDrawer')?.classList.contains('hidden')).toBe(true);
  vm.openDetail('2');await flushPromises();
  expect(document.getElementById('accountDetailTitle')?.textContent).toBe('account-2@example.test');
  vm.closeDetail(false);await flushPromises();
  const currentTrigger=wrapper.get<HTMLButtonElement>('[data-account-detail-id="2"]');
  await currentTrigger.trigger('click');await flushPromises();
  expect(document.activeElement?.id).toBe('btnCloseAccountDetail');
  Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'));await flushPromises();
  expect(document.activeElement).toBe(currentTrigger.element);
  Object.defineProperty(document,'hidden',{configurable:true,value:false});document.dispatchEvent(new Event('visibilitychange'));await flushPromises();
  vm.openDetail('2');await flushPromises();
  vm.setVisible(false);await flushPromises();
  expect(document.getElementById('accountDetailDrawer')?.classList.contains('hidden')).toBe(true);
  expect(notify).not.toHaveBeenCalled();expect(lock).toHaveBeenCalled();
});
it('routes supported actions once and keeps inspection dialogs on the same page owner',async()=>{
  const {api}=readApi(),legacy=vi.fn(),invoke=vi.fn(),inspection=inspectionDependencies();
  wrapper=mount(AccountsPageShell,{attachTo:document.body,props:{adapter:realAdapter(),api,presentation,
    callbacks:{invoke:legacy,openDetail:vi.fn()},detailApi:{roxyProfile:vi.fn()},detailPresentation:{renderBody:()=>'',sourceLabel:()=>''},syncModalScrollLock:vi.fn(),
    initialCapabilities:{},c2aDependencies:c2aDependencies(),emailChangeDependencies:emailChangeDependencies(),inspectionDependencies:inspection,actions:{isSupported:action=>action==='copySelectedAccountEmails',isPending:()=>true,invoke,setVisible:vi.fn(),dispose:vi.fn()}}});
  const vm=wrapper.vm as unknown as InstanceType<typeof AccountsPageShell>;
  vm.setVisible(true);await flushPromises();
  const context=vm.getActionContext();
  await vm.invokeAction('copySelectedAccountEmails',context);
  expect(invoke).toHaveBeenCalledOnce();expect(legacy).not.toHaveBeenCalled();
  expect(vm.isActionPending('copySelectedAccountEmails')).toBe(true);
  const trigger=document.createElement('button');document.body.append(trigger);trigger.focus();
  vm.openInspectionStart({...context,archived:'only'},trigger);await flushPromises();
  expect(document.querySelectorAll('#accountInspectionStart')).toHaveLength(1);
  expect(document.querySelector<HTMLDialogElement>('#accountInspectionStart')?.open).toBe(true);
  expect(document.querySelector('#accountInspectionScope')?.textContent).toContain('已归档');
  vm.closeInspection('start');await flushPromises();expect(document.activeElement).toBe(trigger);
  vm.openInspectionHistory(trigger);await flushPromises();
  expect(inspection.request).toHaveBeenCalledWith('/api/accounts/inspections?page=1',expect.objectContaining({signal:expect.any(AbortSignal)}));
  vm.closeInspection();await flushPromises();expect(document.querySelector<HTMLDialogElement>('#accountInspectionHistory')?.open).toBe(false);
});
it('账号页可查询未确认的受理回执并打开原执行记录', async () => {
  sessionStorage.clear();
  const {api}=readApi();
  const request=vi.fn<(path:string,options?:RequestInit)=>Promise<unknown>>()
    .mockRejectedValueOnce(new TypeError('网络中断'))
    .mockResolvedValueOnce({ok:true,found:true,items:[{task_id:'71',run_id:'72'}]});
  const openReceiptTask=vi.fn();
  const queued:AccountQueuedDependencies={
    refresh:vi.fn(),pollStatuses:vi.fn(),refreshSummary:vi.fn(),reloadTasks:vi.fn(),
    configuredLiveCheckDriver:()=>null,operationWorkers:()=>1,readConfig:vi.fn(),fallbackConfig:()=>[],
    openReceiptTask,openAccountTaskLog:vi.fn(),openLiveLog:vi.fn(),openTasks:vi.fn(),getRowSnapshot:()=>undefined,
    isOwnerActive:()=>true,clearScheduled:vi.fn(),
  };
  const actions=createAccountActions({request,notify:vi.fn(),confirm:()=>true,clipboard:vi.fn(),
    downloadBlob:vi.fn(),downloadUrl:vi.fn(),now:()=>new Date(),schedule:()=>1,reloadCodex:vi.fn(),queued});
  wrapper=mount(AccountsPageShell,{attachTo:document.body,props:{adapter:realAdapter(),api,presentation,
    callbacks:{invoke:vi.fn(),openDetail:vi.fn()},detailApi:{roxyProfile:vi.fn()},
    detailPresentation:{renderBody:()=>'',sourceLabel:()=>''},syncModalScrollLock:vi.fn(),
    initialCapabilities:{},
    c2aDependencies:c2aDependencies(),emailChangeDependencies:emailChangeDependencies(),inspectionDependencies:inspectionDependencies(),actions}});
  const vm=wrapper.vm as unknown as InstanceType<typeof AccountsPageShell>;
  vm.setVisible(true);
  await flushPromises();
  await wrapper.get<HTMLInputElement>('.account-row-check').setValue(true);
  await wrapper.get('#btnCheckSelectedLiveV2').trigger('click');
  await flushPromises();
  const box=wrapper.get('.ac-operation-receipts');
  expect(box.text()).toContain('受理结果未确认');
  expect(wrapper.get<HTMLButtonElement>('#btnCheckSelectedLiveV2').element.disabled).toBe(false);
  expect(request).toHaveBeenCalledOnce();
  await box.get('button').trigger('click');
  await flushPromises();
  expect(request.mock.calls.map(([path,opts])=>[path,opts?.method])).toEqual([
    ['/api/accounts/check-live-bulk','POST'],['/api/accounts/operation-receipt','GET'],
  ]);
  expect(box.text()).toContain('当前查到 1 条任务回执');
  await box.findAll('button').find(button=>button.text().includes('任务 #71'))!.trigger('click');
  expect(openReceiptTask).toHaveBeenCalledWith(71,72);
  await box.findAll('button').find(button=>button.text()==='移除此提示')!.trigger('click');
  expect(wrapper.find('.ac-operation-receipts').exists()).toBe(false);
  sessionStorage.clear();
});

async function mountTeamCandidateShell(){
  const {api}=readApi(),openJoinFromAccounts=vi.fn(),navigate=vi.fn(),notify=vi.fn();
  vi.stubGlobal('TeamsPage',{openJoinFromAccounts,navigate});
  wrapper=mount(AccountsPageShell,{attachTo:document.body,props:{adapter:realAdapter(),api,presentation,
    callbacks:{invoke:vi.fn(),openDetail:vi.fn(),notify},detailApi:{roxyProfile:vi.fn()},
    detailPresentation:{renderBody:()=>'',sourceLabel:()=>''},syncModalScrollLock:vi.fn(),
    initialCapabilities:{},c2aDependencies:c2aDependencies(),emailChangeDependencies:emailChangeDependencies(),
    inspectionDependencies:inspectionDependencies(),
    actions:{isSupported:()=>false,isPending:()=>false,invoke:vi.fn(),setVisible:vi.fn(),dispose:vi.fn()}}});
  const vm=wrapper.vm as unknown as InstanceType<typeof AccountsPageShell>;
  vm.setVisible(true);
  vm.enterTeamCandidateMode({team_id:'7',effective_name:'初始 Team'});
  await flushPromises();
  return{vm,openJoinFromAccounts,navigate,notify};
}
function teamSelectionButton(){
  return wrapper.get('.ac-team-target-banner').findAll<HTMLButtonElement>('button').find(button=>button.text().includes('全量加入')||button.text().includes('正在固定名单'))!;
}

it.each(['退出选人','清空候选','隐藏页面','隐藏后恢复','更换目标','重新进入同一 Team','卸载页面'] as const)('固定名单期间%s会使旧结果失效',async(mode)=>{
  const pending=deferred<Awaited<ReturnType<typeof teamsApi.freezeAccountSelection>>>();
  const freeze=vi.spyOn(teamsApi,'freezeAccountSelection').mockReturnValueOnce(pending.promise);
  const {vm,openJoinFromAccounts,navigate,notify}=await mountTeamCandidateShell();
  await teamSelectionButton().trigger('click');
  expect(teamSelectionButton().text()).toContain('正在固定名单');
  if(mode==='退出选人'){
    expect(wrapper.get<HTMLButtonElement>('.ac-team-target-banner .ac-link').element.disabled).toBe(false);
    await wrapper.get('.ac-team-target-banner .ac-link').trigger('click');
  }
  else if(mode==='清空候选')vm.clearTeamCandidateMode();
  else if(mode==='隐藏页面')vm.setVisible(false);
  else if(mode==='隐藏后恢复'){vm.setVisible(false);vm.setVisible(true);}
  else if(mode==='更换目标')vm.enterTeamCandidateMode({team_id:'8',effective_name:'新 Team'});
  else if(mode==='重新进入同一 Team'){vm.clearTeamCandidateMode();vm.enterTeamCandidateMode({team_id:'7',effective_name:'重新选择 Team'});}
  else wrapper.unmount();
  await flushPromises();
  pending.resolve({selection_id:'91',selection_revision:3,matched_count:30});
  await flushPromises();
  expect(openJoinFromAccounts).not.toHaveBeenCalled();
  expect(freeze.mock.calls[0]?.[2]?.aborted).toBe(true);
  expect(notify).not.toHaveBeenCalled();
  if(mode==='退出选人')expect(navigate).toHaveBeenCalledWith({view:'detail',team_id:'7',section:'members'});
  if(mode==='更换目标')expect(wrapper.get('.ac-team-target-banner').text()).toContain('新 Team');
});

it.each(['成功','失败'] as const)('旧冻结请求%s不会解除新 Team 的提交状态，当前结果才打开加入预检',async(oldResult)=>{
  const old=deferred<Awaited<ReturnType<typeof teamsApi.freezeAccountSelection>>>(),current=deferred<Awaited<ReturnType<typeof teamsApi.freezeAccountSelection>>>();
  const freeze=vi.spyOn(teamsApi,'freezeAccountSelection').mockReturnValueOnce(old.promise).mockReturnValueOnce(current.promise);
  const {vm,openJoinFromAccounts,notify}=await mountTeamCandidateShell();
  await teamSelectionButton().trigger('click');
  vm.enterTeamCandidateMode({team_id:'8',effective_name:'新 Team'});
  await flushPromises();
  expect(teamSelectionButton().element.disabled).toBe(false);
  await teamSelectionButton().trigger('click');
  expect(freeze).toHaveBeenCalledTimes(2);
  if(oldResult==='成功')old.resolve({selection_id:'91',selection_revision:3,matched_count:30});
  else old.reject(new Error('旧名单冻结失败'));
  await flushPromises();
  expect(openJoinFromAccounts).not.toHaveBeenCalled();
  expect(teamSelectionButton().element.disabled).toBe(true);
  expect(wrapper.get('.ac-team-target-banner').text()).toContain('新 Team');
  current.resolve({selection_id:'92',selection_revision:4,matched_count:12});
  await flushPromises();
  expect(openJoinFromAccounts).toHaveBeenCalledOnce();
  expect(openJoinFromAccounts).toHaveBeenCalledWith({mode:'selection',selectionId:'92',selectionRevision:4,selectedCount:12,targetTeamId:'8'});
  expect(wrapper.find('.ac-team-target-banner').exists()).toBe(false);
  expect(notify).not.toHaveBeenCalled();
});

it('当前名单冻结失败时提示原因并恢复提交按钮',async()=>{
  const pending=deferred<Awaited<ReturnType<typeof teamsApi.freezeAccountSelection>>>();
  vi.spyOn(teamsApi,'freezeAccountSelection').mockReturnValueOnce(pending.promise);
  const {openJoinFromAccounts,notify}=await mountTeamCandidateShell();
  await teamSelectionButton().trigger('click');
  pending.reject(new Error('筛选名单已失效'));
  await flushPromises();
  expect(notify).toHaveBeenCalledWith('筛选名单已失效');
  expect(openJoinFromAccounts).not.toHaveBeenCalled();
  expect(teamSelectionButton().element.disabled).toBe(false);
});
