import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises } from '@vue/test-utils';
import { request } from '../../api/client';
import { resetDialogStateForTests } from '../../shared/dialogService';
import { createLocalAccountMutations, type LocalAccountMutationDependencies } from './localMutations';
import type { AccountActionContext } from './useAccounts';
import { accountRow, deferred, realAdapter } from '../../../tests/support/accounts/uiTestSupport';
const fetchMock = vi.fn<typeof fetch>();
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
function context(ids = ['7', '11'], archived = '0'): AccountActionContext {
  return Object.freeze({
    accountIds: Object.freeze(ids),
    archived,
    querySnapshot: realAdapter().normalize(),
    expectedEmails: Object.freeze({ '7': 'one@test', '11': 'two@test' }),
    rowHints: Object.freeze([accountRow(7), accountRow(11)]),
  });
}
function setup(overrides: Partial<LocalAccountMutationDependencies> = {}) {
  const deps: LocalAccountMutationDependencies = {
    request,
    notify: vi.fn(),
    confirm: vi.fn(async () => true),
    prompt: vi.fn(async () => ' user reason '),
    refresh: vi.fn(),
    refreshSummary: vi.fn(),
    removeAcknowledgedSelection: vi.fn(),
    clearSelection: vi.fn(),
    selectionChanged: vi.fn(),
    beginBusy: vi.fn(() => vi.fn()),
    ...overrides,
  };
  return { deps, actions: createLocalAccountMutations(deps) };
}
const posted = () => JSON.parse(String(fetchMock.mock.calls[0]?.[1]?.body));
beforeEach(() => {
  fetchMock.mockReset();
  vi.stubGlobal('fetch', fetchMock);
});
afterEach(() => vi.unstubAllGlobals());
describe('local account mutations', () => {
  it('awaits accepted bulk receipts through deps.request and preserves bigint target identities', async () => {
    const send = vi
      .fn()
      .mockResolvedValueOnce({ ok: true, accepted: true, command_id: '92' })
      .mockResolvedValueOnce({
        ok: true,
        status: 'partial_success',
        items: [
          { key: '9007199254740993', status: 'updated', data: { id: '9007199254740993' } },
          { key: '11', status: 'failed', reason: 'busy' },
        ],
      });
    const { actions, deps } = setup({ request: send }),
      input = context(['9007199254740993', '11']);
    await actions.invoke('deleteSelectedAccounts', input);
    expect(JSON.parse(String(send.mock.calls[0]?.[1]?.body)).account_ids).toEqual(['9007199254740993', 11]);
    expect(send.mock.calls[1]?.[0]).toBe('/api/bulk-mutations/92');
    expect(deps.removeAcknowledgedSelection).toHaveBeenCalledWith(['9007199254740993'], input);
  });
  it('keeps selection and reports an accepted command when polling fails', async () => {
    const send = vi
      .fn()
      .mockResolvedValueOnce({ ok: true, accepted: true, command_id: '93' })
      .mockRejectedValueOnce(new Error('offline'));
    const { actions, deps } = setup({ request: send });
    await actions.invoke('deleteSelectedAccounts', context());
    expect(deps.removeAcknowledgedSelection).not.toHaveBeenCalled();
    expect(deps.notify).toHaveBeenLastCalledWith(expect.stringMatching(/^批量命令已受理.*93/));
  });
  it('clears only successful email-invalid command targets and retains skipped targets', async () => {
    const send = vi
      .fn()
      .mockResolvedValueOnce({ ok: true, accepted: true, command_id: '98' })
      .mockResolvedValueOnce({
        ok: true,
        status: 'partial_success',
        items: [
          { key: '7', status: 'updated' },
          { key: '11', status: 'skipped', reason: 'email_changed' },
        ],
      });
    const { actions, deps } = setup({ request: send }),
      input = context();
    await actions.invoke('setAccountsEmailInvalid:1', input);
    expect(deps.removeAcknowledgedSelection).toHaveBeenCalledWith(['7'], input);
  });
  it('supports existing row and toolbar descriptors without claiming unrelated actions', () => {
    const { actions } = setup();
    for (const name of [
      'account-delete',
      'account-archive:1',
      'account-archive:0',
      'archiveSelectedAccounts',
      'deleteSelectedAccounts',
      'account-email-invalid:1',
      'setAccountsEmailInvalid:0',
      'account-restore',
      'deleteDeactivatedAccounts',
    ])
      expect(actions.isSupported(name)).toBe(true);
    for (const name of ['account-delete:1', 'account-archive:2', 'account-email-invalid:x', 'plan-check'])
      expect(actions.isSupported(name)).toBe(false);
  });
  it('single delete accepts endpoint-bound legacy receipt without id, preserving exact confirmation/body', async () => {
    fetchMock.mockResolvedValue(json({ ok: true, deleted: true }));
    const { actions, deps } = setup();
    const input = context(['7']);
    await actions.invoke('account-delete', input);
    expect(deps.confirm).toHaveBeenCalledWith(
      '确定删除账号 #7？\n\none@test\n\n会从本地账号列表、注册成功邮箱和 token 文件中移除。',
    );
    expect(fetchMock.mock.calls[0]?.[0]).toBe('/api/accounts/7/delete');
    expect(posted()).toEqual({});
    expect(deps.removeAcknowledgedSelection).toHaveBeenCalledWith(['7'], input);
  });
  it.each([{ ok: true }, { ok: true, deleted: false }, { ok: true, deleted: true, id: 99 }, null])(
    'single delete keeps selection on unknown/unmatched receipt %j',
    async (body) => {
      fetchMock.mockResolvedValue(json(body));
      const { actions, deps } = setup();
      await actions.invoke('account-delete', context(['7']));
      expect(deps.removeAcknowledgedSelection).not.toHaveBeenCalled();
      expect(deps.notify).not.toHaveBeenCalledWith('账号已删除');
    },
  );
  it('bulk delete intersects only acknowledged IDs and preserves skipped counts', async () => {
    fetchMock.mockResolvedValue(
      json({
        ok: true,
        deleted: [{ id: 11 }, { id: 99 }, { id: 11 }],
        deleted_count: 1,
        skipped: [{ id: 7, reason: 'busy' }],
      }),
    );
    const { actions, deps } = setup();
    const input = context();
    await actions.invoke('deleteSelectedAccounts', input);
    expect(posted()).toEqual({ account_ids: [7, 11] });
    expect(deps.removeAcknowledgedSelection).toHaveBeenCalledWith(['11'], input);
    expect(deps.notify).toHaveBeenCalledWith('已删除 1 个，跳过 1 个');
  });
  it('archive row requires updated true plus matching id; bulk uses full frozen scope and ack array', async () => {
    fetchMock
      .mockResolvedValueOnce(json({ ok: true, updated: true, id: 7 }))
      .mockResolvedValueOnce(
        json({ ok: true, updated: [{ id: 11 }, { id: 99 }], updated_count: 1, skipped: [] }),
      );
    const { actions, deps } = setup();
    await actions.invoke('account-archive:1', context(['7']));
    expect(posted()).toEqual({ archived: true });
    const input = context(['7', '11'], 'only');
    await actions.invoke('archiveSelectedAccounts', input);
    expect(JSON.parse(String(fetchMock.mock.calls[1]?.[1]?.body))).toEqual({
      account_ids: [7, 11],
      archived: false,
    });
    expect(deps.removeAcknowledgedSelection).toHaveBeenLastCalledWith(['11'], input);
    expect(deps.notify).toHaveBeenLastCalledWith('已恢复 1 个');
  });
  it('selection changes during confirmation do not change request or pending guard', async () => {
    const confirm = deferred<boolean>();
    fetchMock.mockResolvedValue(json({ ok: true, deleted: [], deleted_count: 0, skipped: [] }));
    const { actions } = setup({ confirm: () => confirm.promise });
    const mutable = { ...context(), accountIds: ['7', '11'] };
    const first = actions.invoke('deleteSelectedAccounts', mutable);
    mutable.accountIds.splice(0, 2, '99');
    await actions.invoke('deleteSelectedAccounts', context(['99']));
    expect(fetchMock).not.toHaveBeenCalled();
    expect(actions.isPending('deleteSelectedAccounts', context(['99']))).toBe(true);
    confirm.resolve(true);
    await first;
    expect(posted()).toEqual({ account_ids: [7, 11] });
    expect(actions.isPending('deleteSelectedAccounts', mutable)).toBe(false);
  });
  it('cancel and capability gate send no request and release pending', async () => {
    const { actions, deps } = setup({ confirm: () => false });
    await actions.invoke('account-delete', context(['7']));
    expect(fetchMock).not.toHaveBeenCalled();
    expect(actions.isPending('account-delete', context(['7']))).toBe(false);
    expect(deps.beginBusy).not.toHaveBeenCalled();
    const gated = setup({ canInvoke: () => false });
    await gated.actions.invoke('deleteSelectedAccounts', context());
    expect(gated.deps.confirm).not.toHaveBeenCalled();
  });
  it('email invalid uses captured emails/default reason, reports changed-email skips and keeps selection', async () => {
    fetchMock.mockResolvedValue(
      json({ ok: true, updated_count: 1, skipped: [{ id: 11, reason: 'email_changed' }] }),
    );
    const { actions, deps } = setup({ prompt: () => '   ' });
    const input = context();
    await actions.invoke('setAccountsEmailInvalid:1', input);
    expect(posted()).toEqual({
      account_ids: [7, 11],
      invalid: true,
      reason: '用户确认邮箱失效',
      expected_emails: { '7': 'one@test', '11': 'two@test' },
    });
    expect(deps.notify).toHaveBeenCalledWith('已标记邮箱失效 1 个，跳过 1 个（邮箱可能已变更）');
    expect(deps.removeAcknowledgedSelection).not.toHaveBeenCalled();
    expect(deps.clearSelection).not.toHaveBeenCalled();
  });
  it.each(['missing', 'too-many', 'too-long', 'cancel'])(
    'email invalid preflight %s prevents HTTP',
    async (kind) => {
      const input =
        kind === 'too-many'
          ? context(Array.from({ length: 501 }, (_, i) => String(i + 1)))
          : kind === 'missing'
            ? { ...context(), expectedEmails: {} }
            : context();
      const { actions, deps } = setup({ prompt: vi.fn(() => (kind === 'cancel' ? null : 'a'.repeat(301))) });
      await actions.invoke('setAccountsEmailInvalid:1', input);
      expect(fetchMock).not.toHaveBeenCalled();
      if (kind === 'missing' || kind === 'too-many') expect(deps.prompt).not.toHaveBeenCalled();
      expect(actions.isPending('setAccountsEmailInvalid:1', input)).toBe(false);
    },
  );
  it('clear invalid requires confirmation and submits empty reason without prompt', async () => {
    fetchMock.mockResolvedValue(json({ ok: true, updated_count: 0, skipped: [] }));
    const { actions, deps } = setup();
    await actions.invoke('account-email-invalid:0', context(['7']));
    expect(posted()).toEqual({
      account_ids: [7],
      invalid: false,
      reason: '',
      expected_emails: { '7': 'one@test' },
    });
    expect(deps.prompt).not.toHaveBeenCalled();
    expect(deps.confirm).toHaveBeenCalledWith(
      '确定解除 1 个账号的邮箱失效标记？\n\n仅清除本地标记，邮箱可用性仍需确认。',
    );
  });
  it.each(['account_status', 'codex_status', 'codex_credential_state'])(
    'restore checks %s and preserves the local-only restoration contract',
    async (field) => {
      fetchMock.mockResolvedValue(
        json({ ok: true, id: 7, message: '已解除本地停用标记，请刷新 AT 重新验证；Codex 凭证需重新授权' }),
      );
      const { actions, deps } = setup();
      await actions.invoke('account-restore', {
        ...context(['7']),
        rowHints: [accountRow(7, { [field]: 'DEACTIVATED' })],
      });
      expect(posted()).toEqual({ reason: '已收到 OpenAI 恢复访问通知' });
      expect(deps.confirm).toHaveBeenCalledWith(
        '确定恢复账号 #7？\n\n已确认 OpenAI 恢复访问权限后，解除本地停用标记；历史封禁记录保留，AT 和 Codex 凭证需要重新验证。',
      );
      expect(deps.removeAcknowledgedSelection).not.toHaveBeenCalled();
      expect(deps.refreshSummary).toHaveBeenCalledTimes(1);
    },
  );
  it('restore without deactivation never sends HTTP', async () => {
    const { actions, deps } = setup();
    await actions.invoke('account-restore', context(['7']));
    expect(fetchMock).not.toHaveBeenCalled();
    expect(deps.confirm).not.toHaveBeenCalled();
    expect(deps.notify).toHaveBeenCalledWith('当前账号没有本地停用标记，无需恢复');
  });
  it('delete deactivated uses whole archived scope with empty selection and clears only after confirmed success', async () => {
    fetchMock.mockResolvedValue(json({ ok: true, deleted_count: 0 }));
    const { actions, deps } = setup();
    const input = context([], 'all');
    await actions.invoke('deleteDeactivatedAccounts', input);
    expect(fetchMock.mock.calls[0]?.[0]).toBe('/api/accounts/delete-deactivated');
    expect(posted()).toEqual({ archived: 'all' });
    expect(deps.confirm).toHaveBeenCalledWith(
      '确定删除「全部账号」范围内全部已废账号？\n\n不限当前页，不受勾选、搜索或其他筛选影响。仅删除本地账号记录，保留邮箱池和操作历史。此操作不可撤销。',
    );
    expect(deps.clearSelection).toHaveBeenCalledWith(input);
    expect(deps.refresh).toHaveBeenCalledWith(input);
    expect(deps.refreshSummary).toHaveBeenCalledTimes(1);
  });
  it.each([
    [
      'active',
      { archived: '0', plus_scope: 'non_plus', team_scope: 'non_team' },
      '未归档账号（不含 Plus 和 Team 成员）',
    ],
    ['archived', { archived: 'only' }, '已归档账号'],
    ['plus', { archived: '0', plus_scope: 'plus' }, '未归档 Plus 账号'],
    ['team', { archived: '0', team_scope: 'team' }, '未归档 Team 账号'],
  ] as const)('清理已废按 %s 页面范围提交，并在确认框中标出同一范围', async (view, body, label) => {
    fetchMock.mockResolvedValue(json({ ok: true, deleted_count: 2 }));
    const { actions, deps } = setup();
    const adapter = realAdapter(),
      querySnapshot = adapter.normalize(adapter.viewScope(view));
    const input = { ...context([], querySnapshot.archived), querySnapshot };
    await actions.invoke('deleteDeactivatedAccounts', input);
    expect(posted()).toEqual(body);
    expect(deps.confirm).toHaveBeenCalledWith(expect.stringContaining(`「${label}」`));
  });
  it.each([
    ['plus', true, '归档后可在「归档账号」查看。'],
    ['team', true, '归档后可在「归档账号」查看。'],
    ['archived', false, '恢复后会按当前套餐和 Team 归属显示。'],
  ] as const)('%s 列表按当前范围执行归档或恢复并固定选中名单', async (view, archived, note) => {
    const confirmation = deferred<boolean>(),
      { actions, deps } = setup({ confirm: vi.fn(() => confirmation.promise) });
    fetchMock.mockResolvedValue(
      json({ ok: true, updated: [{ id: 7 }, { id: 11 }], updated_count: 2, skipped: [] }),
    );
    const adapter = realAdapter();
    const querySnapshot = adapter.normalize(adapter.viewScope(view));
    const input = { ...context(['7', '11'], querySnapshot.archived), querySnapshot };
    const result = actions.invoke('archiveSelectedAccounts', input);
    expect(deps.confirm).toHaveBeenCalledWith(expect.stringContaining(note));
    expect(actions.isPending('archiveSelectedAccounts', input)).toBe(true);
    expect(actions.isPending('restoreSelectedAccounts', input)).toBe(true);
    confirmation.resolve(true);
    await result;
    expect(fetchMock.mock.calls[0]?.[0]).toBe('/api/accounts/archive-bulk');
    expect(posted()).toEqual({ account_ids: [7, 11], archived });
    expect(deps.removeAcknowledgedSelection).toHaveBeenCalledWith(['7', '11'], input);
  });
  it.each(['network', 'server', 'malformed'])(
    'delete deactivated %s failure preserves selection but refreshes in finally',
    async (kind) => {
      fetchMock.mockImplementation(() =>
        kind === 'network'
          ? Promise.reject(new Error('offline'))
          : Promise.resolve(
              json(
                kind === 'server' ? { ok: false, error: 'blocked' } : { ok: true },
                kind === 'server' ? 409 : 200,
              ),
            ),
      );
      const { actions, deps } = setup();
      await actions.invoke('deleteDeactivatedAccounts', context());
      expect(deps.clearSelection).not.toHaveBeenCalled();
      expect(deps.refresh).toHaveBeenCalledTimes(1);
      expect(deps.refreshSummary).toHaveBeenCalledTimes(1);
    },
  );
  it('confirmed mutation followed by refresh failure is not replayed or reported as mutation failure', async () => {
    fetchMock.mockResolvedValue(json({ ok: true, deleted: true }));
    const { actions, deps } = setup({
      refresh: async () => {
        throw new Error('refresh offline');
      },
    });
    await actions.invoke('account-delete', context(['7']));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(deps.removeAcknowledgedSelection).toHaveBeenCalledTimes(1);
    expect(deps.notify).toHaveBeenCalledWith('账号已删除');
    expect(deps.notify).toHaveBeenCalledWith(expect.stringContaining('页面刷新失败'));
    expect(deps.notify).not.toHaveBeenCalledWith(expect.stringMatching(/^删除失败/));
  });

  it('defaults omitted confirm and prompt dependencies to declarative dialogs', async () => {
    const originalShowModal = Object.getOwnPropertyDescriptor(HTMLDialogElement.prototype, 'showModal');
    const originalClose = Object.getOwnPropertyDescriptor(HTMLDialogElement.prototype, 'close');
    Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
      configurable: true,
      value(this: HTMLDialogElement) {
        this.open = true;
      },
    });
    Object.defineProperty(HTMLDialogElement.prototype, 'close', {
      configurable: true,
      value(this: HTMLDialogElement) {
        this.open = false;
      },
    });
    try {
      const send = vi.fn().mockResolvedValue({ ok: true, updated_count: 1, skipped: [] });
      const actions = createLocalAccountMutations({
        request: send,
        notify: vi.fn(),
        refresh: vi.fn(),
        refreshSummary: vi.fn(),
        removeAcknowledgedSelection: vi.fn(),
        clearSelection: vi.fn(),
      });
      const emailPending = actions.invoke('account-email-invalid:1', context(['7']));
      await flushPromises();
      const input = document.body.querySelector<HTMLInputElement>('[data-app-confirm-input]');
      expect(input?.value).toBe('用户确认邮箱失效');
      if (input) {
        input.value = '自定义失效原因';
        input.dispatchEvent(new Event('input'));
      }
      await flushPromises();
      document.body
        .querySelector<HTMLFormElement>('.app-confirm-dialog__form')
        ?.dispatchEvent(new Event('submit', { cancelable: true }));
      await emailPending;
      expect(JSON.parse(String(send.mock.calls[0]?.[1]?.body))).toMatchObject({
        invalid: true,
        reason: '自定义失效原因',
      });

      const deletePending = actions.invoke('account-delete', context(['7']));
      await flushPromises();
      expect(document.body.querySelector('#appConfirmDialogMessage')?.textContent).toContain(
        '确定删除账号 #7',
      );
      document.body.querySelector<HTMLButtonElement>('[data-app-confirm-cancel]')?.click();
      await deletePending;
      expect(send).toHaveBeenCalledTimes(1);
    } finally {
      resetDialogStateForTests();
      if (originalShowModal)
        Object.defineProperty(HTMLDialogElement.prototype, 'showModal', originalShowModal);
      else Reflect.deleteProperty(HTMLDialogElement.prototype, 'showModal');
      if (originalClose) Object.defineProperty(HTMLDialogElement.prototype, 'close', originalClose);
      else Reflect.deleteProperty(HTMLDialogElement.prototype, 'close');
    }
  });
});
