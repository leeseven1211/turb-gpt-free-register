import {runInNewContext} from 'node:vm';
import {flushPromises,mount} from '@vue/test-utils';
import {afterEach,beforeEach,expect,it,vi} from 'vitest';
import {accountHelperSource} from '../../shared/legacyHostScriptsTestSupport';
import AccountsPageShell from './AccountsPageShell.vue';
import {presentation,readApi,realAdapter} from './uiTestSupport';

let wrapper:ReturnType<typeof mount>;
beforeEach(()=>{
  document.body.innerHTML=['accountRegistrationReceiptHost','accountDetailHost','accountEmailChangeHost',
    'accountC2aConfirmHost','accountC2aReceiptHost'].map(id=>`<div id="${id}"></div>`).join('');
  vi.stubGlobal('ResizeObserver',class{observe(){}unobserve(){}disconnect(){}});
  vi.stubGlobal('matchMedia',()=>({matches:false,addEventListener(){},removeEventListener(){}}));
});
afterEach(()=>{
  wrapper?.unmount();document.body.replaceChildren();vi.unstubAllGlobals();
});

async function mountPage(){
  const host=vi.fn(),request=vi.fn(async()=>({sources:[]})),invoke=vi.fn();
  wrapper=mount(AccountsPageShell,{attachTo:document.body,props:{
    adapter:realAdapter(),api:readApi().api,presentation,initialCapabilities:{},
    callbacks:{invoke:host,openDetail:vi.fn()},syncModalScrollLock:vi.fn(),
    detailApi:{roxyProfile:vi.fn()},
    detailPresentation:{
      renderBody:()=>'<button data-account-copy-secret="manual_import_line">复制导入资料</button>',
      sourceLabel:()=>'',
    },
    c2aDependencies:{request:vi.fn(),notify:vi.fn(),refreshAccounts:vi.fn(),openTasks:vi.fn()},
    emailChangeDependencies:{request,notify:vi.fn(),refreshAccounts:vi.fn(),openTasks:vi.fn(),syncModalScrollLock:vi.fn()},
    actions:{
      isSupported:action=>action==='account-copy-secret:manual_import_line',
      isPending:()=>false,invoke,setVisible:vi.fn(),dispose:vi.fn(),
    },
  }});
  const vm=wrapper.vm as unknown as InstanceType<typeof AccountsPageShell>;
  for(const dialog of document.querySelectorAll('dialog')){
    dialog.showModal=()=>{dialog.open=true;};
    dialog.close=()=>{dialog.open=false;dialog.dispatchEvent(new Event('close'));};
  }
  vm.setVisible(true);await flushPromises();
  return {vm,invoke,host,request};
}

it('账号页直接打开换绑、C2A 和 Team，沿用触发时的跨页选区与邮箱',async()=>{
  const openJoinFromAccounts=vi.fn();
  vi.stubGlobal('TeamsPage',{openJoinFromAccounts});
  const {vm,host,request}=await mountPage();
  await wrapper.get('.account-row-check').setValue(true);
  vm.setPage(2);await flushPromises();
  await wrapper.get('.account-row-check').setValue(true);
  const context=vm.getActionContext();
  vm.clearSelection();
  await vm.invokeAction('openBulkEmailChangeForSelectedAccounts',context);
  await flushPromises();
  expect(document.getElementById('emailChangeModal')?.dataset.accountIds).toBe('[1,2]');
  vm.closeEmailChange();
  await vm.invokeAction('account-email-change',vm.getActionContext({ids:['2']}));
  await flushPromises();
  expect(document.getElementById('emailChangeModal')?.dataset.accountId).toBe('2');
  expect(request).toHaveBeenCalledTimes(2);
  vm.closeEmailChange();
  await vm.invokeAction('reimportSelectedC2a',context);
  await flushPromises();
  expect(document.getElementById('c2aReimportConfirmCountV2')?.textContent).toBe('2');
  vm.closeC2a();
  await vm.invokeAction('joinSelectedAccountsToTeam',context);
  expect(openJoinFromAccounts).toHaveBeenCalledExactlyOnceWith({
    mode:'explicit',accountIds:['1','2'],expectedEmails:{1:'account-1@example.test',2:'account-2@example.test'},targetTeamId:null,
  });
  expect(host).not.toHaveBeenCalled();
  await vm.invokeAction('bulk-from-selected-accounts',context);
  expect(host).toHaveBeenCalledExactlyOnceWith('bulk-from-selected-accounts',context,null);
});

it('宿主保留建批和任务历史，未知描述符不会再交回 Vue 重复派发',()=>{
  const invokeAction=vi.fn(),open=vi.fn(),fromAccounts=vi.fn();
  const runtime={window:{AccountsPage:{isReady:()=>true,isActionSupported:()=>true,invokeAction},TaskCenter:{open}},
    BulkTasks:{fromAccounts}};
  const dispatch=runInNewContext(accountHelperSource('action-context.js')+accountHelperSource('action-dispatch.js')+
    '\ninvokeAccountAction',runtime);
  const snapshot={accountIds:['1','2'],expectedEmails:{1:'old@example.test'},querySnapshot:{archived:'0'}};
  dispatch('bulk-from-account-filters',snapshot);
  expect(fromAccounts).toHaveBeenCalledExactlyOnceWith(false,'plan_check',{ids:['1','2'],query:snapshot.querySnapshot});
  dispatch('account-task-history',snapshot);
  expect(open).toHaveBeenCalledExactlyOnceWith({filters:{target:'old@example.test'}});
  expect(()=>dispatch('account-action:unknown',snapshot)).toThrow('未支持的账号动作');
  expect(invokeAction).not.toHaveBeenCalled();
});

it('详情抽屉翻页后仍按打开时的账号派发导入资料复制',async()=>{
  const {vm,invoke,host}=await mountPage();
  vm.openDetail('1');await flushPromises();
  vm.setPage(2);await flushPromises();
  await wrapper.get('.account-row-check').setValue(true);
  const trigger=document.querySelector<HTMLButtonElement>('#accountDetailBody button')!;
  trigger.click();await flushPromises();
  expect(invoke).toHaveBeenCalledExactlyOnceWith(
    'account-copy-secret:manual_import_line',expect.objectContaining({accountIds:['1']}),trigger,
  );
  expect(host).not.toHaveBeenCalled();
});
