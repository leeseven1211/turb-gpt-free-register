import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../../api/client';
import { createAccountActions, type AccountActionDependencies } from './actions';
import type { AccountSetupDependencies } from './setupActions';
import type { AccountActionContext, AccountViewRow } from './useAccounts';
import { accountRow, deferred, realAdapter } from '../../../tests/support/accounts/uiTestSupport';
const fetchMock = vi.fn<typeof fetch>();
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
const receipt = (extra: Record<string, unknown> = {}) => ({
  ok: true,
  started_count: 1,
  started: [{ account_id: 7, email: 'seven@test', task_id: 71, run_id: 72 }],
  reused_count: 0,
  reused: [],
  skipped_count: 0,
  skipped: [],
  ...extra,
});
function context(ids = ['7', '11'], rows: AccountViewRow[] = []): AccountActionContext {
  return {
    accountIds: ids,
    expectedEmails: { '7': 'seven@test', '11': 'eleven@test' },
    querySnapshot: realAdapter().normalize(),
    archived: '0',
    rowHints: rows,
  };
}
function setup(
  extra: Partial<AccountSetupDependencies> = {},
  baseExtra: Partial<AccountActionDependencies> = {},
) {
  const chosen = <
    {
      openTask: (id: number | string, runId: number | string | null) => void | Promise<unknown>;
    } & AccountSetupDependencies
  >{
    refresh: async () => {},
    pollStatuses: async () => {},
    operationWorkers: () => 50,
    openTasks: async () => {},
    openTask: async () => {},
    openLog: () => {},
    showRegistrationResult: () => {},
    ...extra,
  };
  const deps = {
    ...chosen,
    refresh: vi.fn(chosen.refresh),
    pollStatuses: vi.fn(chosen.pollStatuses),
    openTasks: vi.fn(chosen.openTasks),
    openTask: vi.fn(chosen.openTask),
    openLog: vi.fn(chosen.openLog),
    showRegistrationResult: vi.fn(chosen.showRegistrationResult),
  };
  const restore = vi.fn();
  const base: AccountActionDependencies = {
    request,
    notify: () => {},
    confirm: () => true,
    clipboard: async () => true,
    downloadBlob() {},
    downloadUrl() {},
    now: () => new Date(),
    schedule: (fn, ms) => setTimeout(fn, ms),
    reloadCodex() {},
    beginBusy: () => restore,
    canInvoke: () => true,
    setup: deps,
    ...baseExtra,
  };
  const callbacks = { ...base, notify: vi.fn(base.notify), confirm: vi.fn(base.confirm) };
  return { actions: createAccountActions(callbacks), deps, callbacks, restore };
}
const body = (index = 0) => JSON.parse(fetchMock.mock.calls[index]![1]!.body as string);
const messages = (h: ReturnType<typeof setup>) => h.callbacks.notify.mock.calls.flat().join(' ');
beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock);
  fetchMock.mockReset();
});
afterEach(() => vi.unstubAllGlobals());

describe('setup and change actions', () => {
  it.each([
    'completeSelectedAccounts',
    'addPasswordSelectedAccounts',
    'retrySelectedCodex',
    'retryAccountRegistration',
  ])('%s 全部未入队时在原页反馈具体原因', async (descriptor) => {
    fetchMock.mockResolvedValue(
      json(
        {
          ok: true,
          accepted: false,
          started: [],
          started_count: 0,
          reused: [],
          reused_count: 0,
          skipped: [{ account_id: 7, reason: '该账号已有正在执行的任务' }],
          skipped_count: 1,
        },
        202,
      ),
    );
    const h = setup();
    await h.actions.invoke(descriptor, context());
    expect(messages(h)).toContain('该账号已有正在执行的任务');
    expect(h.deps.openTasks).not.toHaveBeenCalled();
    expect(h.deps.openTask).not.toHaveBeenCalled();
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
  it('opt-in routing supports real descriptors and rejects unknown action suffixes', () => {
    const missing = setup({}, { setup: undefined });
    expect(missing.actions.isSupported('account-action:complete')).toBe(false);
    const h = setup();
    for (const action of [
      'account-action:password',
      'account-action:twofa',
      'account-action:password_change',
      'account-action:password_reset',
      'account-action:twofa_change',
      'account-action:complete',
      'addPasswordSelectedAccounts',
      'addTwofaSelectedAccounts',
      'changePasswordSelectedAccounts',
      'resetPasswordSelectedAccounts',
      'changeTwofaSelectedAccounts',
      'completeSelectedAccounts',
    ])
      expect(h.actions.isSupported(action)).toBe(true);
    expect(h.actions.isSupported('account-action:delete')).toBe(false);
    expect(fetchMock).not.toHaveBeenCalled();
  });
  it.each([
    ['password', 'password_setup'],
    ['twofa', 'twofa_setup'],
    ['password_change', 'password_change'],
    ['password_reset', 'password_reset_required'],
    ['twofa_change', 'twofa_change'],
    ['complete', 'account_completion'],
  ])('single %s preserves body and opens the accepted task', async (action, _type) => {
    fetchMock.mockResolvedValue(json(receipt(), 202));
    const h = setup();
    await h.actions.invoke(`account-action:${action}`, context(['7']));
    expect(fetchMock.mock.calls[0]![0]).toBe('/api/accounts/7/action');
    expect(body()).toEqual({ action });
    expect(h.deps.openTask).toHaveBeenCalledWith(71, 72);
    expect(h.deps.openTasks).not.toHaveBeenCalled();
  });
  it.each([
    ['addPasswordSelectedAccounts', 'password', 'password_setup'],
    ['addTwofaSelectedAccounts', 'twofa', 'twofa_setup'],
    ['changePasswordSelectedAccounts', 'password_change', 'password_change'],
    ['resetPasswordSelectedAccounts', 'password_reset', 'password_reset_required'],
    ['changeTwofaSelectedAccounts', 'twofa_change', 'twofa_change'],
    ['completeSelectedAccounts', 'complete', 'account_completion'],
  ])('%s 提交批量账号并按类型打开任务列表', async (descriptor, action, type) => {
    fetchMock.mockResolvedValue(json(receipt(), 202));
    const h = setup();
    await h.actions.invoke(descriptor, context());
    expect(fetchMock.mock.calls[0]![0]).toBe('/api/accounts/action-bulk');
    expect(body()).toEqual({ account_ids: [7, 11], action });
    expect(h.deps.openTasks).toHaveBeenCalledWith({ filters: { type, target: '' } });
  });
  it.each([
    ['changePasswordSelectedAccounts', 'password_change', 'password_change'],
    ['resetPasswordSelectedAccounts', 'password_reset', 'password_reset_required'],
    ['changeTwofaSelectedAccounts', 'twofa_change', 'twofa_change'],
  ])('%s 超过原数量上限时完整提交选中账号', async (descriptor, action, type) => {
    for (const count of [21, 501]) {
      fetchMock.mockClear();
      fetchMock.mockResolvedValue(json(receipt({ started_count: count }), 202));
      const ids = Array.from({ length: count }, (_, i) => String(i + 1)),
        h = setup();
      await h.actions.invoke(descriptor!, context(ids));
      expect(h.callbacks.confirm).toHaveBeenCalledWith(expect.stringContaining(`${count} 个账号`));
      expect(fetchMock).toHaveBeenCalledTimes(1);
      expect(fetchMock.mock.calls[0]![0]).toBe('/api/accounts/action-bulk');
      expect(body()).toEqual({ account_ids: ids.map(Number), action });
      expect(h.deps.openTasks).toHaveBeenCalledWith({ filters: { type, target: '' } });
    }
  });
  it('preserves bulk server validation and does not add automatic chunks or 20-limit to supplementation', async () => {
    fetchMock.mockResolvedValue(json({ ok: false, error: '单次最多 500 个账号' }, 400));
    const h = setup();
    await h.actions.invoke(
      'addPasswordSelectedAccounts',
      context(Array.from({ length: 501 }, (_, i) => String(i + 1))),
    );
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(body().account_ids).toHaveLength(501);
    expect(messages(h)).toContain('单次最多 500');
  });
  it('单账号续跑打开任务详情，批量混合动作保留两类任务类型', async () => {
    fetchMock
      .mockResolvedValueOnce(json(receipt({ registration_resume: true }), 202))
      .mockResolvedValueOnce(
        json(receipt({ started: [{ registration_resume: true }, { registration_resume: false }] }), 202),
      );
    const h = setup();
    await h.actions.invoke('account-action:twofa', context(['7']));
    await h.actions.invoke('addTwofaSelectedAccounts', context());
    expect(h.deps.openTask).toHaveBeenCalledWith(71, 72);
    expect(h.deps.openTasks).toHaveBeenCalledWith({
      filters: { type: 'registration_resume,twofa_setup', target: '' },
    });
  });
  it('受理后的补全刷新失败仍打开任务详情且不重复提交', async () => {
    fetchMock.mockResolvedValue(json(receipt(), 202));
    const h = setup({
      refresh: async () => {
        throw new Error('refresh offline');
      },
    });
    await h.actions.invoke('account-action:complete', context(['7']));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(h.deps.openTask).toHaveBeenCalledTimes(1);
    expect(messages(h)).toContain('请求已处理，但页面更新失败');
  });
  it('受理后打开任务并释放按钮，账号列表在后台刷新', async () => {
    fetchMock.mockResolvedValue(json(receipt(), 202));
    const delayed = deferred<unknown>(),
      h = setup({ refresh: () => delayed.promise, openTasks: () => delayed.promise });
    await h.actions.invoke('account-action:complete', context(['7']));
    expect(h.deps.openTask).toHaveBeenCalledTimes(1);
    expect(h.deps.refresh).toHaveBeenCalledTimes(1);
    expect(h.restore).toHaveBeenCalledTimes(1);
    delayed.resolve(undefined);
  });
  it('批量 descriptor 即使只有一个账号也只打开类型列表', async () => {
    fetchMock.mockResolvedValue(json(receipt(), 202));
    const h = setup();
    await h.actions.invoke('retryAccountRegistration', context(['7']));
    expect(h.deps.openTasks).toHaveBeenCalledWith({ filters: { type: 'registration', target: '' } });
    expect(h.deps.openTask).not.toHaveBeenCalled();
  });
  it('单账号受理但没有任务标识时按目标和类型打开列表', async () => {
    fetchMock.mockResolvedValue(json({ ok: true, accepted: true, message: '已入队' }, 202));
    const h = setup();
    await h.actions.invoke('account-action:password', context(['7']));
    expect(h.deps.openTasks).toHaveBeenCalledWith({
      filters: { type: 'password_setup', target: 'seven@test' },
    });
    expect(h.deps.openTask).not.toHaveBeenCalled();
  });
  it('批量只有 accepted 标记但没有开始数量时不自动导航', async () => {
    fetchMock.mockResolvedValue(json({ ok: true, accepted: true, started_count: 0, started: [] }, 202));
    const h = setup();
    await h.actions.invoke('completeSelectedAccounts', context());
    expect(h.deps.openTasks).not.toHaveBeenCalled();
    expect(h.deps.openTask).not.toHaveBeenCalled();
  });
  it('没有开始或复用任务时不自动导航', async () => {
    fetchMock.mockResolvedValue(
      json({ ok: true, started_count: 0, started: [], reused_count: 0, reused: [] }, 202),
    );
    const h = setup();
    await h.actions.invoke('account-action:password', context(['7']));
    expect(h.deps.openTasks).not.toHaveBeenCalled();
    expect(h.deps.openTask).not.toHaveBeenCalled();
  });
});

describe('Codex operations and Sub2 receipts', () => {
  it.each([
    ['codex-stop', '/api/codex/stop', { email: 'seven@test' }],
    ['codex-retry', '/api/codex/retry', { email: 'seven@test' }],
  ])('%s freezes email across confirmation', async (descriptor, url, want) => {
    fetchMock.mockResolvedValue(json(receipt(), 202));
    const input = context(['7']);
    const h = setup(
      {},
      {
        confirm: () => {
          (input.expectedEmails as Record<string, string>)['7'] = 'changed@test';
          return true;
        },
      },
    );
    await h.actions.invoke(descriptor, input);
    expect(fetchMock.mock.calls[0]![0]).toBe(url);
    expect(body()).toEqual(want);
    if (descriptor === 'codex-retry') expect(h.deps.openTask).toHaveBeenCalledWith(71, 72);
    else {
      expect(h.deps.openTasks).not.toHaveBeenCalled();
      expect(h.deps.openTask).not.toHaveBeenCalled();
    }
  });
  it.each([
    ['stopSelectedCodex', '/api/codex/stop-bulk'],
    ['retrySelectedCodex', '/api/codex/retry-bulk'],
  ])('%s preserves whole selection and current confirmation scope', async (descriptor, url) => {
    fetchMock.mockResolvedValue(json(receipt({ stopped_count: 1, skipped: [{ id: 11 }] }), 202));
    const h = setup();
    await h.actions.invoke(descriptor, context());
    expect(fetchMock.mock.calls[0]![0]).toBe(url);
    expect(body()).toEqual({ account_ids: [7, 11] });
    expect(h.callbacks.confirm.mock.calls[0]![0]).toContain('2 个账号');
    if (descriptor === 'retrySelectedCodex') {
      expect(h.callbacks.confirm.mock.calls[0]![0]).toContain('并发线程数：50');
      expect(h.callbacks.confirm.mock.calls[0]![0]).toContain('手机接码仅在开关开启');
      expect(h.deps.openTasks).toHaveBeenCalledWith({ filters: { target: '', type: 'codex_retry' } });
    }
  });
  it('Sub2 入队后保留简短反馈并打开任务列表', async () => {
    const queued = [{ accepted: true, task_id: 71, run_id: 72, status: 'queued' }];
    fetchMock.mockResolvedValue(
      json({ ok: true, accepted: true, queued_count: 1, queued, skipped_count: 2, failed_count: 3 }, 202),
    );
    const h = setup();
    await h.actions.invoke('uploadSelectedCodexSub2', context());
    expect(fetchMock.mock.calls[0]![0]).toBe('/api/accounts/codex/upload-sub2-bulk');
    expect(body()).toEqual({ account_ids: [7, 11] });
    expect(h.deps.openTasks).toHaveBeenCalledWith({ filters: { type: 'sub2api_manual_upload', target: '' } });
    expect(h.deps.openTask).not.toHaveBeenCalled();
    expect(messages(h)).toContain(
      '手动上传已入队 1 个，未入队 5 个，请在任务中心查看结果；未入队原因：服务端未返回原因，请重试',
    );
    expect(messages(h)).not.toContain('已上传');
    expect(h.deps.pollStatuses).not.toHaveBeenCalled();
  });
  it('Sub2 仅返回入队数量时也打开任务列表', async () => {
    fetchMock.mockResolvedValue(
      json({ ok: true, accepted: true, queued_count: 1, skipped_count: 0, failed_count: 0 }, 202),
    );
    const h = setup();
    await h.actions.invoke('uploadSelectedCodexSub2', context());
    expect(h.deps.openTasks).toHaveBeenCalledWith({ filters: { type: 'sub2api_manual_upload', target: '' } });
    expect(h.deps.openTask).not.toHaveBeenCalled();
  });
  it('supports the legacy synchronous Sub2 response and polls statuses only there', async () => {
    fetchMock.mockResolvedValue(json({ ok: true, uploaded_count: 2, skipped_count: 1, failed_count: 0 }));
    const h = setup();
    await h.actions.invoke('uploadSelectedCodexSub2', context());
    expect(messages(h)).toContain('已上传 2 个，跳过/失败 1 个');
    expect(h.deps.pollStatuses).toHaveBeenCalledTimes(1);
  });
  it('cancel and HTTP error never refresh or replay; controls release', async () => {
    const cancelled = setup({}, { confirm: () => false });
    await cancelled.actions.invoke('codex-stop', context(['7']));
    expect(fetchMock).not.toHaveBeenCalled();
    fetchMock.mockResolvedValue(json({ ok: false, error: 'busy' }, 409));
    const h = setup();
    await h.actions.invoke('codex-retry', context(['7']));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(h.deps.refresh).not.toHaveBeenCalled();
    expect(h.deps.openTasks).not.toHaveBeenCalled();
    expect(h.restore).toHaveBeenCalledTimes(1);
    expect(messages(h)).toContain('触发补跑失败: busy');
  });
});

describe('registration retry', () => {
  it('手动回执入口优先统一任务并保留大整数任务与运行标识', async () => {
    const item = {
      account_id: 7,
      task_id: 71,
      operation_task_id: '9007199254740993',
      run_id: 72,
      operation_run_id: '9007199254740995',
    };
    fetchMock.mockResolvedValue(json(receipt({ started: [item] }), 202));
    const h = setup();
    await h.actions.invoke('account-registration-retry', context(['7']));
    const [shown, , open] = h.deps.showRegistrationResult.mock.calls[0]!;
    await open([shown.started[0]!]);
    expect(h.deps.openTasks).toHaveBeenLastCalledWith({
      filters: { target: 'seven@test' },
      taskId: '9007199254740993',
      runId: '9007199254740995',
    });
    expect(h.deps.openLog).not.toHaveBeenCalled();
  });
  it('原任务历史入口保留大整数来源任务标识且不提交业务请求', async () => {
    const h = setup();
    expect(h.actions.isSupported('account-registration-task:9007199254740993')).toBe(true);
    await h.actions.invoke('account-registration-task:9007199254740993', context(['7']));
    expect(h.deps.openLog).toHaveBeenCalledExactlyOnceWith('9007199254740993');
    expect(fetchMock).not.toHaveBeenCalled();
  });
  it('单账号提交空对象并打开统一任务详情，不回退源任务', async () => {
    fetchMock.mockResolvedValue(
      json(
        receipt({ started: [{ account_id: 7, task_id: 71, operation_task_id: 99, run_id: 72, job_id: 17 }] }),
        202,
      ),
    );
    const h = setup();
    await h.actions.invoke(
      'account-registration-retry',
      context(
        ['7'],
        [
          accountRow(7, {
            email: 'seven@test',
            registration_retry: {
              available: true,
              active: false,
              source_job_id: 17,
              action: 'complete',
              label: '补齐注册步骤',
              reason: null,
            },
          }),
        ],
      ),
    );
    expect(fetchMock.mock.calls[0]![0]).toBe('/api/accounts/7/registration-retry');
    expect(body()).toEqual({});
    expect(h.callbacks.confirm.mock.calls[0]![0]).toContain('账号 #7补齐注册步骤');
    expect(h.deps.openTask).toHaveBeenCalledWith(99, 72);
    expect(h.deps.openTasks).not.toHaveBeenCalled();
    expect(h.deps.openLog).not.toHaveBeenCalled();
    expect(h.deps.showRegistrationResult).toHaveBeenCalledTimes(1);
  });
  it('批量保留数量反馈但不自动打开回执面板', async () => {
    const result = receipt({
      started_count: 0,
      started: [{ account_id: 7, task_id: 71 }],
      reused_count: null,
      reused: [{ account_id: 11, task_id: 81 }],
      skipped_count: 1,
      skipped: [{ account_id: 12, reason: '<script>reason</script>' }],
    });
    fetchMock.mockResolvedValue(json(result, 202));
    const h = setup();
    await h.actions.invoke('retryAccountRegistration', context());
    expect(fetchMock.mock.calls[0]![0]).toBe('/api/accounts/registration-retry-bulk');
    expect(body()).toEqual({ account_ids: [7, 11] });
    expect(messages(h)).toContain('已创建 0 个，进行中 1 个，跳过 1 个');
    expect(h.deps.showRegistrationResult).not.toHaveBeenCalled();
    expect(h.deps.openTasks).toHaveBeenCalledWith({ filters: { type: 'registration', target: '' } });
    expect(h.deps.openTask).not.toHaveBeenCalled();
  });
  it('all-skipped 200 retains receipt and does not invent a task or trigger job log', async () => {
    fetchMock.mockResolvedValue(
      json(
        receipt({
          started_count: 0,
          started: [],
          skipped_count: 1,
          skipped: [{ account_id: 7, reason: 'already complete' }],
        }),
      ),
    );
    const h = setup();
    await h.actions.invoke('account-registration-retry', context(['7']));
    expect(h.deps.showRegistrationResult).toHaveBeenCalledTimes(1);
    expect(h.deps.openTasks).not.toHaveBeenCalled();
    expect(h.deps.openLog).not.toHaveBeenCalled();
    expect(messages(h)).toContain('已创建 0 个，进行中 0 个，跳过 1 个');
  });
  it('registration overlapping single/bulk requests are blocked per account until receipt and refresh settle', async () => {
    const response = deferred<Response>();
    fetchMock.mockReturnValue(response.promise);
    const h = setup();
    const first = h.actions.invoke('retryAccountRegistration', context());
    await h.actions.invoke('account-registration-retry', context(['11']));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(messages(h)).toContain('正在提交');
    expect(h.actions.isPending('account-registration-retry', context(['11']))).toBe(true);
    response.resolve(json(receipt(), 202));
    await first;
    expect(h.actions.isPending('account-registration-retry', context(['11']))).toBe(false);
  });
  it('source job fallback waits for TaskCenter and never opens early', async () => {
    const opened = deferred<unknown>();
    const h = setup({ openTasks: () => opened.promise });
    const pending = h.actions.invoke('account-registration-task:17', context(['7']));
    await Promise.resolve();
    expect(h.deps.openTasks).toHaveBeenCalledWith({
      filters: { target: 'seven@test' },
      taskId: undefined,
      runId: null,
    });
    expect(h.deps.openLog).not.toHaveBeenCalled();
    opened.resolve(undefined);
    await pending;
    expect(h.deps.openLog).toHaveBeenCalledWith(17);
    expect(fetchMock).not.toHaveBeenCalled();
  });
  it('单账号回执仍可手动打开任务并保留不可信文本', async () => {
    fetchMock.mockResolvedValue(
      json(
        receipt({
          started: [],
          started_count: 0,
          reused_count: 2,
          reused: [
            { account_id: 7, operation_task_id: 81, run_id: 82, email: '<img>@test' },
            { account_id: 11, job_id: 18 },
          ],
        }),
        202,
      ),
    );
    const h = setup();
    await h.actions.invoke('account-registration-retry', context(['7']));
    expect(h.deps.showRegistrationResult).toHaveBeenCalledTimes(1);
    const [shown, , open] = h.deps.showRegistrationResult.mock.calls[0]!;
    await open([shown.reused[0]!]);
    expect(h.deps.openTasks).toHaveBeenCalledWith({
      filters: { target: '<img>@test' },
      taskId: 81,
      runId: 82,
    });
    await open([...shown.reused]);
    expect(h.deps.openTasks).toHaveBeenLastCalledWith({
      filters: { target: '' },
      taskId: undefined,
      runId: null,
    });
    expect(h.deps.openLog).not.toHaveBeenCalled();
  });
  it('accepted registration keeps receipt when refresh fails without repeating POST', async () => {
    fetchMock.mockResolvedValue(json(receipt(), 202));
    const h = setup({
      refresh: async () => {
        throw new Error('offline');
      },
    });
    await h.actions.invoke('account-registration-retry', context(['7']));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(h.deps.showRegistrationResult).toHaveBeenCalledTimes(1);
    expect(messages(h)).toContain('注册重跑请求已处理，页面更新失败: offline');
    expect(messages(h)).not.toContain('注册重跑提交失败');
  });
});
