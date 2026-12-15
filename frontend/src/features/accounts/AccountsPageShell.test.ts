import {flushPromises,mount} from '@vue/test-utils';
import {afterEach,beforeEach,expect,it,vi} from 'vitest';
import AccountsPageShell from './AccountsPageShell.vue';
import {accountRow,deferred,listResponse,presentation,readApi,realAdapter} from './uiTestSupport';
import {createAccountActions} from './actions';

function c2aDependencies(){return{request:vi.fn(),notify:vi.fn(),refreshAccounts:vi.fn(),openTasks:vi.fn()};}
function emailChangeDependencies(){return{request:vi.fn(async()=>({sources:[{value:'outlook',label:'Outlook',enabled:true}]})),notify:vi.fn(),refreshAccounts:vi.fn(),openTasks:vi.fn(),syncModalScrollLock:vi.fn()};}

let wrapper:ReturnType<typeof mount>;
beforeEach(()=>{
  document.body.innerHTML='<div id="accountRegistrationReceiptHost"></div><div id="accountDetailHost"></div><div id="accountEmailChangeHost"></div><div id="accountC2aConfirmHost"></div>';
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
    c2aDependencies:c2aDependencies(),emailChangeDependencies:emailChangeDependencies(),actions}});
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
  vm.setAccountView('archived');await flushPromises();
  vm.setToolbarBusyLabel('archiveSelectedAccounts');await flushPromises();
  expect(document.querySelector('#btnArchiveSelectedAccountsV2')?.textContent).toBe('恢复选中');
  vm.setAccountView('plus');await flushPromises();
  expect(wrapper.get('#btnArchiveSelectedAccountsV2').text()).toBe('归档选中');
  expect(wrapper.find('#btnRestoreSelectedAccountsV2').exists()).toBe(false);
  vm.setAccountView('team');await flushPromises();
  const teamArchive=wrapper.get<HTMLButtonElement>('#btnArchiveSelectedAccountsV2');
  expect(teamArchive.text()).toBe('归档选中');
  expect(teamArchive.element.disabled).toBe(true);
  await wrapper.get<HTMLInputElement>('.account-row-check').setValue(true);
  vm.setPage(2);await flushPromises();
  await wrapper.get<HTMLInputElement>('.account-row-check').setValue(true);
  await teamArchive.trigger('click');
  expect(legacy).toHaveBeenCalledWith('archiveSelectedAccounts',expect.objectContaining({
    accountIds:['1','2'],querySnapshot:expect.objectContaining({archived:'0',team_scope:'team'}),
  }),teamArchive.element);
  vm.setAccountView('active');await flushPromises();
  expect(wrapper.find('#btnRestoreSelectedAccountsV2').exists()).toBe(false);
});
afterEach(()=>{wrapper?.unmount();document.body.replaceChildren();vi.restoreAllMocks();vi.unstubAllGlobals();});
it.each([
  ['浏览器隐藏',false],['账号页面隐藏',false],['列表失效',false],
  ['浏览器隐藏',true],['账号页面隐藏',true],['列表失效',true],
] as const)(
  '密码列走单账号复制动作，%s后提前恢复可见=%s 时保留在途和禁用状态',async(mode,restoreWhilePending)=>{
  const {api}=readApi();
  api.list=vi.fn(async(_query,page,size)=>{
    if(page===2)throw new Error('第二页加载失败');
    return listResponse([accountRow(7,{has_account_password:true}),accountRow(8,{has_account_password:true})],page,size);
  });
  const response=deferred<unknown>(),request=vi.fn(()=>response.promise);
  const clipboard=vi.fn(async()=>true),notify=vi.fn(),legacy=vi.fn();
  const actions=createAccountActions({
    request,clipboard,notify,confirm:()=>true,downloadBlob:vi.fn(),downloadUrl:vi.fn(),
    now:()=>new Date(),schedule:()=>1,reloadCodex:vi.fn(),
  });
  wrapper=mount(AccountsPageShell,{attachTo:document.body,props:{
    adapter:realAdapter(),api,presentation,callbacks:{invoke:legacy,openDetail:vi.fn()},
    detailApi:{roxyProfile:vi.fn()},detailPresentation:{renderBody:()=>'',sourceLabel:()=>''},
    syncModalScrollLock:vi.fn(),initialCapabilities:{},c2aDependencies:c2aDependencies(),
    emailChangeDependencies:emailChangeDependencies(),actions,
  }});
  const vm=wrapper.vm as unknown as InstanceType<typeof AccountsPageShell>;
  vm.setVisible(true);
  await flushPromises();
  await wrapper.get<HTMLInputElement>('input.account-row-check[data-account-id="8"]').setValue(true);
  const copy=(id=7)=>wrapper.find<HTMLButtonElement>(`.col-password button[data-account-copy-secret="account_password"][data-account-id="${id}"]`);
  const propagated=vi.fn();
  wrapper.element.addEventListener('click',propagated);
  expect(copy().exists()).toBe(true);
  const trigger=copy().element;
  trigger.focus();
  expect(document.activeElement).toBe(trigger);
  trigger.click();
  await flushPromises();
  expect(request).toHaveBeenCalledExactlyOnceWith('/api/accounts/7/secret?field=account_password');
  expect(copy().element.disabled).toBe(true);
  expect(copy(8).element.disabled).toBe(false);
  expect(propagated).not.toHaveBeenCalled();
  expect(legacy).not.toHaveBeenCalled();
  expect(vm.getActionContext().accountIds).toEqual(['8']);

  const setDocumentHidden=(hidden:boolean)=>{
    Object.defineProperty(document,'hidden',{configurable:true,value:hidden});
    document.dispatchEvent(new Event('visibilitychange'));
  };
  const restore=()=>{
    if(mode==='浏览器隐藏')setDocumentHidden(false);
    else if(mode==='账号页面隐藏')vm.setVisible(true);
    else vm.setPage(1);
  };
  if(mode==='浏览器隐藏')setDocumentHidden(true);
  else if(mode==='账号页面隐藏')vm.setVisible(false);
  else vm.setPage(2);
  await flushPromises();
  if(mode==='列表失效')expect(wrapper.text()).toContain('第二页加载失败');
  expect(copy().element.disabled).toBe(true);
  if(restoreWhilePending){
    restore();
    await flushPromises();
    expect(copy().element.disabled).toBe(true);
    copy().element.click();
    await flushPromises();
    expect(request).toHaveBeenCalledTimes(1);
  }
  response.resolve({ok:true,id:7,field:'account_password',value:'synthetic-password'});
  await flushPromises();
  expect(clipboard).toHaveBeenCalledExactlyOnceWith('synthetic-password',false);
  expect(notify).toHaveBeenCalledExactlyOnceWith('账号密码已复制');
  if(!restoreWhilePending){
    expect(copy().element.disabled).toBe(true);
    copy().element.click();
    await flushPromises();
    expect(request).toHaveBeenCalledTimes(1);
    restore();
    await flushPromises();
  }
  expect(copy().element.disabled).toBe(false);
  expect(clipboard).toHaveBeenCalledTimes(1);
});

it('浏览器标签往返后空闲密码复制按钮保留键盘焦点',async()=>{
  const {api}=readApi();
  api.list=async(_query,page,size)=>listResponse([accountRow(7,{has_account_password:true})],page,size);
  wrapper=mount(AccountsPageShell,{attachTo:document.body,props:{
    adapter:realAdapter(),api,presentation,callbacks:{invoke:vi.fn(),openDetail:vi.fn()},
    detailApi:{roxyProfile:vi.fn()},detailPresentation:{renderBody:()=>'',sourceLabel:()=>''},
    syncModalScrollLock:vi.fn(),initialCapabilities:{},c2aDependencies:c2aDependencies(),
    emailChangeDependencies:emailChangeDependencies(),
    actions:{isSupported:()=>false,isPending:()=>false,invoke:vi.fn(),setVisible:vi.fn(),dispose:vi.fn()},
  }});
  (wrapper.vm as unknown as InstanceType<typeof AccountsPageShell>).setVisible(true);
  await flushPromises();
  const copy=()=>wrapper.get<HTMLButtonElement>('.col-password button[data-account-copy-secret="account_password"]').element;
  const trigger=copy();
  trigger.focus();
  expect(document.activeElement).toBe(trigger);
  Object.defineProperty(document,'hidden',{configurable:true,value:true});
  document.dispatchEvent(new Event('visibilitychange'));
  await flushPromises();
  expect(copy().disabled).toBe(true);
  Object.defineProperty(document,'hidden',{configurable:true,value:false});
  document.dispatchEvent(new Event('visibilitychange'));
  await flushPromises();
  expect(copy().disabled).toBe(false);
  expect(document.activeElement===copy()).toBe(true);
});

it('封号扫描产生首个未发现结果时，风险筛选立即提供该选项', async () => {
  const {api} = readApi();
  let scanStatus = 'running';
  const account = () => accountRow(1, {deactivation_mail_scan_status: scanStatus, deactivation_mail_detected: false});
  api.list = vi.fn(async (_query, page, size) => ({
    ...listResponse([account()], page, size, 1),
    facets: {risk: [{value: scanStatus === 'success' ? 'clear' : 'pending', count: 1}]},
  }));
  api.statuses = async (_query, page, size) => ({
    ok: true, items: [{...account(), last_password_auth_status: null, plan_promotion_country: null,
      plan_details_revision: 'v1', plan_summary: {promotions: null, countries: []}}],
    total: 1, page, page_size: size, offset: 0, limit: size, revision: scanStatus,
    status_fields: ['deactivation_mail_scan_status', 'deactivation_mail_detected'],
    queue: {workers: 1, registration_workers: 1, queue_limit: 100, min_interval: 0, jitter: 0},
  });
  wrapper = mount(AccountsPageShell, {attachTo: document.body, props: {
    adapter: realAdapter(), api,
    presentation: {...presentation, facetLabel: (group, value) => group === 'risk' ? '' : presentation.facetLabel(group, value)},
    callbacks: {invoke: vi.fn(), openDetail: vi.fn()},
    detailApi: {roxyProfile: vi.fn()}, detailPresentation: {renderBody: () => '', sourceLabel: () => ''},
    syncModalScrollLock: vi.fn(), initialCapabilities: {}, c2aDependencies: c2aDependencies(),
    emailChangeDependencies: emailChangeDependencies(),
    actions: {isSupported: () => false, isPending: () => false, invoke: vi.fn(), setVisible: vi.fn(), dispose: vi.fn()},
  }});
  const vm = wrapper.vm as unknown as InstanceType<typeof AccountsPageShell>;
  vm.setVisible(true);
  await flushPromises();
  await wrapper.get('button[aria-label="筛选封号邮件"]').trigger('click');
  await flushPromises();
  const option = (value: string) => document.querySelector<HTMLInputElement>(
    `[aria-label="筛选封号邮件"] input[value="${value}"]`,
  );
  expect(option('pending')).not.toBeNull();
  expect(option('clear')).toBeNull();
  scanStatus = 'success';
  await vm.pollStatuses();
  await flushPromises();
  expect(api.list).toHaveBeenCalledTimes(2);
  expect(option('pending')).toBeNull();
  const clear = option('clear');
  expect(clear?.closest('label')?.textContent).toContain('未发现');
  clear?.click();
  await flushPromises();
  expect(vm.getActionContext().querySnapshot.filters.risk).toEqual(['clear']);
});

it('账号全部导入成功时向页面通知保留成功类型',async()=>{
  const {api}=readApi(),notify=vi.fn();
  api.importAccounts=vi.fn(async()=>({ok:true as const,imported_count:1,duplicate_count:0,invalid_count:0,rows:[]}));
  vi.spyOn(window,'scrollTo').mockImplementation(()=>{});
  wrapper=mount(AccountsPageShell,{attachTo:document.body,props:{adapter:realAdapter(),api,presentation,
    callbacks:{invoke:vi.fn(),openDetail:vi.fn(),notify},detailApi:{roxyProfile:vi.fn()},
    detailPresentation:{renderBody:()=>'',sourceLabel:()=>''},syncModalScrollLock:vi.fn(),initialCapabilities:{},
    c2aDependencies:c2aDependencies(),emailChangeDependencies:emailChangeDependencies(),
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
    initialCapabilities:{},c2aDependencies:c2aDependencies(),emailChangeDependencies:emailChangeDependencies(),actions:{isSupported:()=>false,isPending:()=>false,invoke:vi.fn(),setVisible:vi.fn(),dispose:vi.fn()}}});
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
