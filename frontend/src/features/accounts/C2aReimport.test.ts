import { DOMWrapper, flushPromises, mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import C2aReimport from './C2aReimport.vue';
import AccountsPageShell from './AccountsPageShell.vue';
import type { C2aReimportDependencies } from './useC2aReimport';
import type { AccountActionContext } from './useAccounts';
import { deferred, presentation, readApi, realAdapter } from '../../../tests/support/accounts/uiTestSupport';
const wrappers: ReturnType<typeof mount>[] = [];
function context(): AccountActionContext {
  return {
    accountIds: ['7', '8', '9', '10'],
    expectedEmails: {},
    querySnapshot: realAdapter().normalize(),
    archived: '0',
    rowHints: [],
  };
}
function setup(overrides: Partial<C2aReimportDependencies> = {}) {
  const deps: C2aReimportDependencies = {
    request: vi.fn(async () => ({ accepted: true, queued_count: 1, queued: [{ task_id: 71, run_id: 72 }] })),
    notify: vi.fn(),
    refreshAccounts: vi.fn(),
    selectionChanged: vi.fn(),
    openTasks: vi.fn(),
    ...overrides,
  };
  const w = mount(C2aReimport, { attachTo: document.body, props: { deps } });
  wrappers.push(w);
  return { w, deps, body: new DOMWrapper(document.body) };
}
beforeEach(() => {
  document.body.innerHTML = '<div id="accountC2aConfirmHost"></div>';
  Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
    configurable: true,
    value: function (this: HTMLDialogElement) {
      this.open = true;
    },
  });
  Object.defineProperty(HTMLDialogElement.prototype, 'close', {
    configurable: true,
    value: function (this: HTMLDialogElement, value = '') {
      this.open = false;
      this.returnValue = value;
      this.dispatchEvent(new Event('close'));
    },
  });
});
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
  vi.restoreAllMocks();
  document.body.replaceChildren();
});
describe('C2A确认与持久任务回执', () => {
  it('保留全部确认警告与原生dialog语义，打开不发请求', async () => {
    const { w, deps, body } = setup();
    w.vm.open(context());
    await flushPromises();
    expect(body.get('#c2aReimportConfirmCountV2').text()).toBe('4');
    expect(body.get('#c2aReimportConfirmModal').attributes()).toMatchObject({
      'aria-labelledby': 'c2aReimportConfirmTitle',
      'aria-describedby': 'c2aReimportConfirmDescription',
    });
    for (const text of [
      '查到唯一的同邮箱 C2A 账号时覆盖 AT；未找到时新建账号',
      '不会刷新本地 AT，也不会重新登录',
      '唯一匹配时覆盖 AT，未找到时新建；同邮箱存在多条账号时不执行覆盖',
      '自动移除异常账号',
      '自动移除限流账号',
      '异常账号可能恢复正常',
    ])
      expect(body.text()).toContain(text);
    expect(deps.request).not.toHaveBeenCalled();
  });
  it('冻结跨页ID，仅提交一次；pending禁止取消关闭和Escape', async () => {
    const pending = deferred<unknown>();
    const { w, deps, body } = setup({ request: () => pending.promise });
    const input = context(),
      trigger = document.createElement('button');
    trigger.textContent = '重新导入C2A';
    document.body.append(trigger);
    w.vm.open(input, trigger);
    await flushPromises();
    input.accountIds = ['99'];
    await body.get('#btnConfirmC2aReimportV2').trigger('click');
    await body.get('#btnConfirmC2aReimportV2').trigger('click');
    expect(body.get<HTMLButtonElement>('#btnCancelC2aReimportV2').element.disabled).toBe(true);
    const event = new Event('cancel', { cancelable: true });
    body.get('#c2aReimportConfirmModal').element.dispatchEvent(event);
    expect(event.defaultPrevented).toBe(true);
    expect(w.vm.close()).toBe(false);
    expect(trigger.disabled).toBe(true);
    pending.resolve({ accepted: true, queued_count: 1, queued: [{ task_id: 71, run_id: 72 }] });
    await flushPromises();
    expect(body.get<HTMLDialogElement>('#c2aReimportConfirmModal').element.open).toBe(false);
    expect(trigger.disabled).toBe(false);
    expect(trigger.textContent).toBe('重新导入C2A');
    expect(deps.refreshAccounts).not.toHaveBeenCalled();
  });
  it('入队后关闭确认并进入C2A任务列表，单个回执也不自动打开详情', async () => {
    const queued = [{ accepted: true, task_id: '9007199254740993', run_id: '9007199254740995' }],
      skipped = [
        { id: 8, email: 'first@test', error_code: 'busy', reason: '已有任务', task_id: 88, run_id: 89 },
      ],
      failed = [{ id: 9, email: '<img>', error_code: 'deactivated', error: '<script>失败</script>' }];
    const request = vi.fn(async () => ({
      accepted: true,
      queued_count: 1,
      skipped_count: 1,
      failed_count: 1,
      queued,
      skipped,
      failed,
    }));
    const openTask = vi.fn();
    const { w, deps, body } = setup({ request, openTask } as unknown as Partial<C2aReimportDependencies>);
    w.vm.open(context());
    await flushPromises();
    await body.get('#btnConfirmC2aReimportV2').trigger('click');
    await flushPromises();
    expect(request).toHaveBeenCalledTimes(1);
    expect(request).toHaveBeenCalledWith(
      '/api/accounts/c2a/sync-bulk',
      expect.objectContaining({ method: 'POST', body: JSON.stringify({ account_ids: [7, 8, 9, 10] }) }),
    );
    expect(deps.openTasks).toHaveBeenCalledExactlyOnceWith({
      filters: { type: 'c2a_session_reimport', target: '' },
    });
    expect(openTask).not.toHaveBeenCalled();
    expect(deps.notify).toHaveBeenCalledWith(
      'C2A 重新导入已入队 1 个，未入队 2 个，请在任务中心查看结果；未入队原因：已有任务；<script>失败</script>',
    );
    expect(body.get<HTMLDialogElement>('#c2aReimportConfirmModal').element.open).toBe(false);
  });
  it('全部未入队时保留原因且不自动进入任务列表', async () => {
    const request = vi.fn(async () => ({
      accepted: true,
      queued_count: 0,
      skipped_count: 1,
      failed_count: 1,
      queued: [],
      skipped: [{ reason: '已有任务' }],
      failed: [{ error: '已停用' }],
    }));
    const { w, deps, body } = setup({ request });
    w.vm.open(context());
    await flushPromises();
    await body.get('#btnConfirmC2aReimportV2').trigger('click');
    await flushPromises();
    expect(deps.openTasks).not.toHaveBeenCalled();
    expect(deps.notify).toHaveBeenCalledWith(
      'C2A 重新导入已入队 0 个，未入队 2 个，请在任务中心查看结果；未入队原因：已有任务；已停用',
    );
  });
  it('失败保留弹窗并允许重试，取消不发请求', async () => {
    const request = vi
      .fn()
      .mockRejectedValueOnce(new Error('offline'))
      .mockResolvedValue({ accepted: true, queued_count: 0, queued: [] });
    const { w, deps, body } = setup({ request });
    w.vm.open(context());
    await flushPromises();
    await body.get('#btnConfirmC2aReimportV2').trigger('click');
    await flushPromises();
    expect(body.get<HTMLElement>('#c2aReimportConfirmStatusV2').element.hidden).toBe(true);
    expect(deps.notify).toHaveBeenCalledExactlyOnceWith(
      expect.stringMatching(/重新导入 C2A 失败.*offline.*再次提交/),
    );
    expect(body.get<HTMLDialogElement>('#c2aReimportConfirmModal').element.open).toBe(true);
    expect(deps.selectionChanged).toHaveBeenCalled();
    await body.get('#btnConfirmC2aReimportV2').trigger('click');
    await flushPromises();
    expect(request).toHaveBeenCalledTimes(2);
    w.vm.open(context());
    await flushPromises();
    await body.get('#btnCancelC2aReimportV2').trigger('click');
    expect(request).toHaveBeenCalledTimes(2);
  });
  it('旧同步响应刷新账号；刷新失败保持已处理回执且关闭，不能误报请求失败', async () => {
    const request = vi.fn(async () => ({
      accepted: false,
      updated_count: 2,
      skipped_count: 1,
      failed_count: 0,
    }));
    const { w, deps, body } = setup({
      request,
      refreshAccounts: async () => {
        throw new Error('read offline');
      },
    });
    w.vm.open(context());
    await flushPromises();
    await body.get('#btnConfirmC2aReimportV2').trigger('click');
    await flushPromises();
    expect(deps.notify).toHaveBeenCalledWith(
      'C2A 已重新导入 2 个，跳过/失败 1 个；未入队原因：服务端未返回原因，请重试',
    );
    expect(deps.notify).toHaveBeenCalledWith(expect.stringContaining('页面更新失败'));
    expect(deps.notify).not.toHaveBeenCalledWith(expect.stringMatching(/^重新导入 C2A 失败/));
    expect(body.get<HTMLDialogElement>('#c2aReimportConfirmModal').element.open).toBe(false);
    expect(request).toHaveBeenCalledTimes(1);
  });
  it('取消后下一帧回到收起的更多summary，关闭事件延迟不影响新弹窗', async () => {
    vi.useFakeTimers();
    const more = document.createElement('details');
    more.id = 'accountsMoreActionsV2';
    more.innerHTML = '<summary tabindex="0">更多</summary><button>重新导入</button>';
    document.body.append(more);
    more.open = true;
    const trigger = more.querySelector('button')!;
    const { w, body } = setup();
    w.vm.open(context(), trigger);
    await flushPromises();
    w.vm.close();
    more.open = false;
    await vi.advanceTimersByTimeAsync(20);
    expect(document.activeElement).toBe(more.querySelector('summary'));
    Object.defineProperty(HTMLDialogElement.prototype, 'close', {
      configurable: true,
      value: function (this: HTMLDialogElement) {
        this.open = false;
        setTimeout(() => this.dispatchEvent(new Event('close')), 0);
      },
    });
    w.vm.open(context(), trigger);
    await flushPromises();
    w.vm.close();
    w.vm.open(context(), trigger);
    await flushPromises();
    await vi.advanceTimersByTimeAsync(0);
    expect(body.get<HTMLDialogElement>('#c2aReimportConfirmModal').element.open).toBe(true);
    vi.useRealTimers();
  });
  it('卸载不取消已发POST且保留接受反馈，不回写新UI', async () => {
    const pending = deferred<unknown>();
    const request = vi.fn(() => pending.promise);
    const { w, deps, body } = setup({ request });
    w.vm.open(context());
    await flushPromises();
    await body.get('#btnConfirmC2aReimportV2').trigger('click');
    w.unmount();
    pending.resolve({ accepted: true, queued_count: 1, queued: [{ task_id: 71, run_id: 72 }] });
    await flushPromises();
    expect(deps.notify).toHaveBeenCalledWith(expect.stringContaining('请在任务中心查看结果'));
    expect(body.find('#c2aReimportConfirmModal').exists()).toBe(false);
    expect(request).toHaveBeenCalledTimes(1);
  });
  it('提交期间改变跨页选择仍保持工具栏C2A禁用，完成后按最新选择恢复', async () => {
    document.body.innerHTML +=
      '<div id="accountRegistrationReceiptHost"></div><div id="accountDetailHost"></div><div id="accountEmailChangeHost"></div>';
    const pending = deferred<unknown>(),
      request = vi.fn((_path: string, _options?: RequestInit) => pending.promise),
      { api } = readApi();
    const notify = vi.fn();
    const shell = mount(AccountsPageShell, {
      attachTo: document.body,
      props: {
        adapter: realAdapter(),
        api,
        presentation,
        callbacks: { invoke: vi.fn(), openDetail: vi.fn(), notify },
        detailApi: { roxyProfile: vi.fn() },
        syncModalScrollLock: vi.fn(),
        initialCapabilities: {},
        c2aDependencies: { request, notify, refreshAccounts: vi.fn(), openTasks: vi.fn() },
        emailChangeDependencies: {
          request: vi.fn(),
          notify,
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
    wrappers.push(shell);
    const vm = shell.vm as unknown as InstanceType<typeof AccountsPageShell>;
    vm.setVisible(true);
    await flushPromises();
    await shell.get<HTMLInputElement>('.account-row-check').setValue(true);
    await flushPromises();
    const button = document.getElementById('btnReimportSelectedC2aV2') as HTMLButtonElement;
    expect(button.disabled).toBe(false);
    button.click();
    await flushPromises();
    document.getElementById('btnConfirmC2aReimportV2')!.click();
    await flushPromises();
    expect(button.disabled).toBe(true);
    vm.setPage(2);
    await flushPromises();
    await shell.get<HTMLInputElement>('.account-row-check').setValue(true);
    await flushPromises();
    expect(button.disabled).toBe(true);
    vm.clearSelection();
    await flushPromises();
    expect(button.disabled).toBe(true);
    await shell.get<HTMLInputElement>('.account-row-check').setValue(true);
    await flushPromises();
    expect(button.disabled).toBe(true);
    pending.resolve({ accepted: true, queued_count: 1, queued: [{ task_id: 71, run_id: 72 }] });
    await flushPromises();
    expect(button.disabled).toBe(false);
    expect(request).toHaveBeenCalledTimes(1);
    expect(request.mock.calls[0]![1]).toMatchObject({ body: JSON.stringify({ account_ids: [1] }) });
  });
});
