import { ref } from 'vue';
import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import AccountsPageShell from './AccountsPageShell.vue';
import { deferred, presentation, readApi, realAdapter } from '../../../tests/support/accounts/uiTestSupport';
import { createAccountActions } from './actions';
import { createAccountShellDispatch } from './useAccountShellDispatch';
import { teamsApi } from '../../api/teams';
import type { AccountQueuedDependencies } from './queuedActions';

let wrapper: ReturnType<typeof mount>;
beforeEach(() => {
  document.body.innerHTML = [
    'accountRegistrationReceiptHost',
    'accountDetailHost',
    'accountEmailChangeHost',
    'accountC2aConfirmHost',
  ]
    .map((id) => `<div id="${id}"></div>`)
    .join('');
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {}, removeEventListener() {} }));
});
afterEach(() => {
  wrapper?.unmount();
  document.body.replaceChildren();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

async function mountPage() {
  const host = vi.fn(),
    openJoinFromAccounts = vi.fn(),
    onOpenBulkFromAccounts = vi.fn(),
    request = vi.fn(async () => ({ sources: [] })),
    invoke = vi.fn();
  wrapper = mount(AccountsPageShell, {
    attachTo: document.body,
    props: {
      adapter: realAdapter(),
      api: readApi().api,
      teamBridge: { openJoinFromAccounts },
      onOpenBulkFromAccounts,
      presentation,
      initialCapabilities: {},
      callbacks: { invoke: host, openDetail: vi.fn() },
      syncModalScrollLock: vi.fn(),
      detailApi: { roxyProfile: vi.fn() },
      detailPresentation: {
        buildSections: (row) => [
          {
            title: '健康与安全',
            items: [],
            notes: [{ label: '手动导入凭据', copyImportId: String(row.id) }],
          },
        ],
        sourceLabel: () => '',
      },
      c2aDependencies: { request: vi.fn(), notify: vi.fn(), refreshAccounts: vi.fn(), openTasks: vi.fn() },
      emailChangeDependencies: {
        request,
        notify: vi.fn(),
        refreshAccounts: vi.fn(),
        openTasks: vi.fn(),
        syncModalScrollLock: vi.fn(),
      },
      actions: {
        isSupported: (action) => action === 'account-copy-secret:manual_import_line',
        isPending: () => false,
        invoke,
        setVisible: vi.fn(),
        dispose: vi.fn(),
      },
    },
  });
  const vm = wrapper.vm as unknown as InstanceType<typeof AccountsPageShell>;
  for (const dialog of document.querySelectorAll('dialog')) {
    dialog.showModal = () => {
      dialog.open = true;
    };
    dialog.close = () => {
      dialog.open = false;
      dialog.dispatchEvent(new Event('close'));
    };
  }
  vm.setVisible(true);
  await flushPromises();
  return { vm, invoke, host, request, openJoinFromAccounts, onOpenBulkFromAccounts };
}

it('账号页直接打开换绑、C2A 和 Team，沿用触发时的跨页选区与邮箱', async () => {
  const { vm, host, request, openJoinFromAccounts, onOpenBulkFromAccounts } = await mountPage();
  await wrapper.get('.account-row-check').setValue(true);
  vm.setPage(2);
  await flushPromises();
  await wrapper.get('.account-row-check').setValue(true);
  const context = vm.getActionContext();
  await wrapper.get('#btnEmailChangeSelectedV2').trigger('click');
  await flushPromises();
  expect(document.getElementById('emailChangeModal')?.dataset.accountIds).toBe('[1,2]');
  vm.closeEmailChange();
  await flushPromises();
  await wrapper.get('.acc-v2-more-btn').trigger('click');
  await flushPromises();
  expect(document.querySelector('.ac-row-menu')?.textContent).toContain('换绑邮箱');
  document.querySelector<HTMLButtonElement>('[data-account-email-change="2"]')!.click();
  await flushPromises();
  expect(document.getElementById('emailChangeModal')?.dataset.accountId).toBe('2');
  expect(request).toHaveBeenCalledTimes(2);
  vm.closeEmailChange();
  await wrapper.get('#btnReimportSelectedC2aV2').trigger('click');
  await flushPromises();
  expect(document.getElementById('c2aReimportConfirmCountV2')?.textContent).toBe('2');
  document.getElementById('btnCancelC2aReimportV2')!.click();
  await wrapper.get('#btnJoinTeamSelectedV2').trigger('click');
  expect(openJoinFromAccounts).toHaveBeenCalledExactlyOnceWith({
    mode: 'explicit',
    accountIds: ['1', '2'],
    expectedEmails: { 1: 'account-1@example.test', 2: 'account-2@example.test' },
    targetTeamId: null,
  });
  expect(host).not.toHaveBeenCalled();
  const button = wrapper.get('#btnBulkFromSelectedAccounts');
  await button.trigger('click');
  vm.clearSelection();
  expect(onOpenBulkFromAccounts).toHaveBeenCalledExactlyOnceWith(true, {
    ids: ['1', '2'],
    query: context.querySnapshot,
  });
  expect(Object.isFrozen(context.accountIds)).toBe(true);
  expect(host).not.toHaveBeenCalled();
});

it('外壳派发仅路由建批与任务历史，空选区提示选号且领域执行器拒绝未知描述符', async () => {
  const onOpenBulkFromAccounts = vi.fn(),
    onOpenTaskHistory = vi.fn(),
    notify = vi.fn(),
    fallbackInvoke = vi.fn();
  const actions = createAccountActions({
    request: vi.fn(),
    notify,
    confirm: () => true,
    clipboard: vi.fn(async () => true),
    downloadBlob: vi.fn(),
    downloadUrl: vi.fn(),
    now: () => new Date(),
    schedule: () => 1,
    reloadCodex: vi.fn(),
  });
  const dispatch = createAccountShellDispatch({
    actions,
    callbacks: { invoke: fallbackInvoke, openDetail: vi.fn(), notify },
    teamJoin: vi.fn(),
    removeAcknowledgedSelection: vi.fn(),
    emailChange: ref(undefined),
    c2a: ref(undefined),
    onOpenBulkFromAccounts,
    onOpenTaskHistory,
  });
  const snapshot = {
    accountIds: ['1', '2'],
    expectedEmails: { 1: 'old@example.test' },
    querySnapshot: realAdapter().normalize({ archived: '0' }),
    archived: '0' as const,
    rowHints: [],
  };
  await dispatch('bulk-from-account-filters', snapshot, null);
  expect(onOpenBulkFromAccounts).toHaveBeenCalledExactlyOnceWith(false, {
    ids: ['1', '2'],
    query: snapshot.querySnapshot,
  });
  await dispatch('account-task-history', snapshot, null);
  expect(onOpenTaskHistory).toHaveBeenCalledExactlyOnceWith('old@example.test');
  await dispatch('account-task-history', { ...snapshot, accountIds: [], expectedEmails: {} }, null);
  expect(notify).toHaveBeenCalledWith('请先选择账号');
  expect(onOpenTaskHistory).toHaveBeenCalledTimes(1);
  await expect(actions.invoke('account-action:unknown', snapshot, null)).rejects.toThrow('未支持的账号动作');
});

it('详情抽屉翻页后仍按打开时的账号派发导入资料复制', async () => {
  const { vm, invoke, host } = await mountPage();
  vm.openDetail('1');
  await flushPromises();
  vm.setPage(2);
  await flushPromises();
  await wrapper.get('.account-row-check').setValue(true);
  const trigger = document.querySelector<HTMLButtonElement>('#accountDetailBody button')!;
  trigger.click();
  await flushPromises();
  expect(invoke).toHaveBeenCalledExactlyOnceWith(
    'account-copy-secret:manual_import_line',
    expect.objectContaining({ accountIds: ['1'] }),
    trigger,
  );
  expect(host).not.toHaveBeenCalled();
});

it('账号页可查询未确认的受理回执并打开原执行记录', async () => {
  sessionStorage.clear();
  const { api } = readApi();
  const request = vi
    .fn<(path: string, options?: RequestInit) => Promise<unknown>>()
    .mockRejectedValueOnce(new TypeError('网络中断'))
    .mockResolvedValueOnce({ ok: true, found: true, items: [{ task_id: '71', run_id: '72' }] });
  const openReceiptTask = vi.fn();
  const queued: AccountQueuedDependencies = {
    refresh: vi.fn(),
    pollStatuses: vi.fn(),
    refreshSummary: vi.fn(),
    configuredLiveCheckDriver: () => null,
    operationWorkers: () => 1,
    readConfig: vi.fn(),
    fallbackConfig: () => [],
    openReceiptTask,
    openAccountTaskLog: vi.fn(),
    openLiveLog: vi.fn(),
    openTasks: vi.fn(),
    isOwnerActive: () => true,
  };
  const actions = createAccountActions({
    request,
    notify: vi.fn(),
    confirm: () => true,
    clipboard: vi.fn(),
    downloadBlob: vi.fn(),
    downloadUrl: vi.fn(),
    now: () => new Date(),
    schedule: () => 1,
    reloadCodex: vi.fn(),
    queued,
  });
  wrapper = mount(AccountsPageShell, {
    attachTo: document.body,
    props: {
      adapter: realAdapter(),
      api,
      presentation,
      callbacks: { invoke: vi.fn(), openDetail: vi.fn() },
      detailApi: { roxyProfile: vi.fn() },
      syncModalScrollLock: vi.fn(),
      initialCapabilities: {},
      c2aDependencies: { request: vi.fn(), notify: vi.fn(), refreshAccounts: vi.fn(), openTasks: vi.fn() },
      emailChangeDependencies: {
        request: vi.fn(),
        notify: vi.fn(),
        refreshAccounts: vi.fn(),
        openTasks: vi.fn(),
        syncModalScrollLock: vi.fn(),
      },
      actions,
    },
  });
  const vm = wrapper.vm as unknown as InstanceType<typeof AccountsPageShell>;
  vm.setVisible(true);
  await flushPromises();
  await wrapper.get<HTMLInputElement>('.account-row-check').setValue(true);
  await wrapper.get('#btnCheckSelectedLiveV2').trigger('click');
  await flushPromises();
  const box = wrapper.get('.ac-operation-receipts');
  expect(box.text()).toContain('受理结果未确认');
  expect(wrapper.get<HTMLButtonElement>('#btnCheckSelectedLiveV2').element.disabled).toBe(false);
  expect(request).toHaveBeenCalledOnce();
  await box.get('button').trigger('click');
  await flushPromises();
  expect(request.mock.calls.map(([path, opts]) => [path, opts?.method])).toEqual([
    ['/api/accounts/check-live-bulk', 'POST'],
    ['/api/accounts/operation-receipt', 'GET'],
  ]);
  expect(box.text()).toContain('当前查到 1 条任务回执');
  await box
    .findAll('button')
    .find((button) => button.text().includes('任务 #71'))!
    .trigger('click');
  expect(openReceiptTask).toHaveBeenCalledWith(71, 72);
  await box
    .findAll('button')
    .find((button) => button.text() === '移除此提示')!
    .trigger('click');
  expect(wrapper.find('.ac-operation-receipts').exists()).toBe(false);
  sessionStorage.clear();
});

async function mountTeamCandidateShell() {
  const { api } = readApi(),
    openJoinFromAccounts = vi.fn(),
    navigate = vi.fn(),
    notify = vi.fn();
  wrapper = mount(AccountsPageShell, {
    attachTo: document.body,
    props: {
      adapter: realAdapter(),
      api,
      presentation,
      teamBridge: { openJoinFromAccounts, navigate },
      callbacks: { invoke: vi.fn(), openDetail: vi.fn(), notify },
      detailApi: { roxyProfile: vi.fn() },
      syncModalScrollLock: vi.fn(),
      initialCapabilities: {},
      c2aDependencies: { request: vi.fn(), notify: vi.fn(), refreshAccounts: vi.fn(), openTasks: vi.fn() },
      emailChangeDependencies: {
        request: vi.fn(),
        notify: vi.fn(),
        refreshAccounts: vi.fn(),
        openTasks: vi.fn(),
        syncModalScrollLock: vi.fn(),
      },

      actions: {
        isSupported: () => false,
        isPending: () => false,
        invoke: vi.fn(),
        setVisible: vi.fn(),
        dispose: vi.fn(),
      },
    },
  });
  const vm = wrapper.vm as unknown as InstanceType<typeof AccountsPageShell>;
  vm.setVisible(true);
  vm.enterTeamCandidateMode({ team_id: '7', effective_name: '初始 Team' });
  await flushPromises();
  return { vm, openJoinFromAccounts, navigate, notify };
}
function teamSelectionButton() {
  return wrapper
    .get('.ac-team-target-banner')
    .findAll<HTMLButtonElement>('button')
    .find((button) => button.text().includes('全量加入') || button.text().includes('正在固定名单'))!;
}

it.each([
  '退出选人',
  '清空候选',
  '隐藏页面',
  '隐藏后恢复',
  '更换目标',
  '重新进入同一 Team',
  '卸载页面',
] as const)('固定名单期间%s会使旧结果失效', async (mode) => {
  const pending = deferred<Awaited<ReturnType<typeof teamsApi.freezeAccountSelection>>>();
  const freeze = vi.spyOn(teamsApi, 'freezeAccountSelection').mockReturnValueOnce(pending.promise);
  const { vm, openJoinFromAccounts, navigate, notify } = await mountTeamCandidateShell();
  await teamSelectionButton().trigger('click');
  expect(teamSelectionButton().text()).toContain('正在固定名单');
  if (mode === '退出选人') {
    expect(wrapper.get<HTMLButtonElement>('.ac-team-target-banner .ac-link').element.disabled).toBe(false);
    await wrapper.get('.ac-team-target-banner .ac-link').trigger('click');
  } else if (mode === '清空候选') vm.clearTeamCandidateMode();
  else if (mode === '隐藏页面') vm.setVisible(false);
  else if (mode === '隐藏后恢复') {
    vm.setVisible(false);
    vm.setVisible(true);
  } else if (mode === '更换目标') vm.enterTeamCandidateMode({ team_id: '8', effective_name: '新 Team' });
  else if (mode === '重新进入同一 Team') {
    vm.clearTeamCandidateMode();
    vm.enterTeamCandidateMode({ team_id: '7', effective_name: '重新选择 Team' });
  } else wrapper.unmount();
  await flushPromises();
  pending.resolve({ selection_id: '91', selection_revision: 3, matched_count: 30 });
  await flushPromises();
  expect(openJoinFromAccounts).not.toHaveBeenCalled();
  expect(freeze.mock.calls[0]?.[2]?.aborted).toBe(true);
  expect(notify).not.toHaveBeenCalled();
  if (mode === '退出选人')
    expect(navigate).toHaveBeenCalledWith({ view: 'detail', team_id: '7', section: 'members' });
  if (mode === '更换目标') expect(wrapper.get('.ac-team-target-banner').text()).toContain('新 Team');
});

it.each(['成功', '失败'] as const)(
  '旧冻结请求%s不会解除新 Team 的提交状态，当前结果才打开加入预检',
  async (oldResult) => {
    const old = deferred<Awaited<ReturnType<typeof teamsApi.freezeAccountSelection>>>(),
      current = deferred<Awaited<ReturnType<typeof teamsApi.freezeAccountSelection>>>();
    const freeze = vi
      .spyOn(teamsApi, 'freezeAccountSelection')
      .mockReturnValueOnce(old.promise)
      .mockReturnValueOnce(current.promise);
    const { vm, openJoinFromAccounts, notify } = await mountTeamCandidateShell();
    await teamSelectionButton().trigger('click');
    vm.enterTeamCandidateMode({ team_id: '8', effective_name: '新 Team' });
    await flushPromises();
    expect(teamSelectionButton().element.disabled).toBe(false);
    await teamSelectionButton().trigger('click');
    expect(freeze).toHaveBeenCalledTimes(2);
    if (oldResult === '成功') old.resolve({ selection_id: '91', selection_revision: 3, matched_count: 30 });
    else old.reject(new Error('旧名单冻结失败'));
    await flushPromises();
    expect(openJoinFromAccounts).not.toHaveBeenCalled();
    expect(teamSelectionButton().element.disabled).toBe(true);
    expect(wrapper.get('.ac-team-target-banner').text()).toContain('新 Team');
    current.resolve({ selection_id: '92', selection_revision: 4, matched_count: 12 });
    await flushPromises();
    expect(openJoinFromAccounts).toHaveBeenCalledOnce();
    expect(openJoinFromAccounts).toHaveBeenCalledWith({
      mode: 'selection',
      selectionId: '92',
      selectionRevision: 4,
      selectedCount: 12,
      targetTeamId: '8',
    });
    expect(wrapper.find('.ac-team-target-banner').exists()).toBe(false);
    expect(notify).not.toHaveBeenCalled();
  },
);

it('当前名单冻结失败时提示原因并恢复提交按钮', async () => {
  const pending = deferred<Awaited<ReturnType<typeof teamsApi.freezeAccountSelection>>>();
  vi.spyOn(teamsApi, 'freezeAccountSelection').mockReturnValueOnce(pending.promise);
  const { openJoinFromAccounts, notify } = await mountTeamCandidateShell();
  await teamSelectionButton().trigger('click');
  pending.reject(new Error('筛选名单已失效'));
  await flushPromises();
  expect(notify).toHaveBeenCalledWith('筛选名单已失效');
  expect(openJoinFromAccounts).not.toHaveBeenCalled();
  expect(teamSelectionButton().element.disabled).toBe(false);
});
