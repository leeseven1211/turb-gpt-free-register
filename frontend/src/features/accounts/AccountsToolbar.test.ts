import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { accountHelperSource } from '../../../tests/support/shared/legacyHostScriptsTestSupport';
import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, expect, it, vi } from 'vitest';
import AccountsToolbar from './AccountsToolbar.vue';
import {
  accountActionButton,
  ACCOUNT_GLOBAL_TOOL_SECTIONS,
  ACCOUNT_TOOLBAR_BUTTONS,
  ACCOUNT_TOOLBAR_SECTIONS,
} from './accountToolbar';
import { realAdapter, deferred } from '../../../tests/support/accounts/uiTestSupport';
import type { AccountActionContext } from './useAccounts';

let wrapper: ReturnType<typeof mount> | undefined;
afterEach(() => {
  wrapper?.unmount();
  wrapper = undefined;
  document.body.replaceChildren();
});

function fixture(selectedCount = 2) {
  const context: AccountActionContext = Object.freeze({
    accountIds: Object.freeze(['7', '8']),
    expectedEmails: Object.freeze({ '7': 'seven@test', '8': 'eight@test' }),
    querySnapshot: realAdapter().normalize(),
    archived: '0',
    rowHints: [],
  });
  const invoke = vi.fn(),
    notify = vi.fn(),
    getContext = vi.fn(() => context);
  wrapper = mount(AccountsToolbar, {
    attachTo: document.body,
    props: {
      state: { selectedCount, archived: false },
      capabilities: {},
      getContext,
      invoke,
      notify,
    },
  });
  return { invoke, notify, getContext, context, flush: () => flushPromises() };
}
const quickIds = [
  'btnCopySelectedTokensV2',
  'btnRefreshSelectedTokenV2',
  'btnCopySelectedLinesV2',
  'btnRetrySelectedCodexV2',
  'btnArchiveSelectedAccountsV2',
];
const quick = () =>
  Array.from(document.querySelectorAll<HTMLButtonElement>('#accountsQuickActionsV2 button')).map(
    (button) => button.dataset.accountShortcut,
  );
const shortcut = (id: string) =>
  document.querySelector<HTMLButtonElement>(`[data-account-shortcut="${id}"]`)!;
const button = (id: string) => document.getElementById(id) as HTMLButtonElement;
const menuIds = () =>
  Array.from(document.querySelectorAll('#accountsMoreActionsV2 .toolbar-overflow-section')).map((section) =>
    Array.from(section.querySelectorAll('button')).map((button) => button.id),
  );
const toolMenuIds = () =>
  Array.from(document.querySelectorAll('#accountsGlobalToolsV2 .toolbar-overflow-section')).map((section) =>
    Array.from(section.querySelectorAll('button')).map((button) => button.id),
  );
const expectedActions = [
  ['btnCheckSelectedLiveV2', 'checkSelectedLive', true, 'live_check'],
  ['btnCheckSelectedPlansV2', 'checkSelectedPlans', true, 'plan_check'],
  ['btnRefreshSelectedTokenV2', 'refreshSelectedToken', true, 'token_refresh'],
  ['btnCompleteSelectedAccountsV2', 'completeSelectedAccounts', true, undefined],
  ['btnRetrySelectedRegistrationV2', 'retryAccountRegistration', true, undefined],
  ['btnRetrySelectedCodexV2', 'retrySelectedCodex', true, 'codex_retry'],
  ['btnAddPasswordSelectedAccountsV2', 'addPasswordSelectedAccounts', true, 'password_setup'],
  ['btnChangePasswordSelectedAccountsV2', 'changePasswordSelectedAccounts', true, 'password_setup'],
  ['btnResetPasswordSelectedAccountsV2', 'resetPasswordSelectedAccounts', true, 'password_setup'],
  ['btnAddTwofaSelectedAccountsV2', 'addTwofaSelectedAccounts', true, undefined],
  ['btnChangeTwofaSelectedAccountsV2', 'changeTwofaSelectedAccounts', true, 'twofa_change'],
  ['btnEmailChangeSelectedV2', 'openBulkEmailChangeForSelectedAccounts', true, undefined],
  ['btnReimportSelectedC2aV2', 'reimportSelectedC2a', true, 'c2a_sync'],
  ['btnUploadSelectedCodexSub2V2', 'uploadSelectedCodexSub2', true, 'sub2_upload'],
  ['btnDownloadSelectedCpaV2', 'downloadSelectedCpa', true, 'cpa_download'],
  ['btnJoinTeamSelectedV2', 'joinSelectedAccountsToTeam', true, undefined],
  ['btnAddSelectedAccountsToSales', 'addSelectedAccountsToSales', true, undefined],
  ['btnBulkFromSelectedAccounts', 'bulk-from-selected-accounts', false, undefined],
  ['btnCopySelectedEmailsV2', 'copySelectedAccountEmails', true, undefined],
  ['btnCopySelectedPasswordsV2', 'copySelectedAccountPasswords', true, undefined],
  ['btnCopySelectedTotpsV2', 'copySelectedAccountTotpSecrets', true, undefined],
  ['btnCopySelectedTokensV2', 'copySelectedAccountTokens', true, undefined],
  ['btnCopySelectedLinesV2', 'copySelectedAccountLines', true, undefined],
  ['btnDownloadSelectedTxtV2', 'downloadSelectedAccountTxt', true, undefined],
  ['btnDownloadSelectedSessionsV2', 'downloadSelectedAccountSessions', true, undefined],
  ['btnArchiveSelectedAccountsV2', 'archiveSelectedAccounts', true, undefined],
  ['btnMarkSelectedEmailInvalidV2', 'setAccountsEmailInvalid:1', true, undefined],
  ['btnClearSelectedEmailInvalidV2', 'setAccountsEmailInvalid:0', true, undefined],
  ['btnStopSelectedCodexV2', 'stopSelectedCodex', true, undefined],
  ['btnDeleteSelectedAccountsV2', 'deleteSelectedAccounts', true, undefined],
  ['btnBulkFromAccountFilters', 'bulk-from-account-filters', false, undefined],
  ['btnDeleteDeactivatedAccounts', 'deleteDeactivatedAccounts', false, undefined],
] as const;

it('菜单保留32个操作、批量六组与全局工具两组及组内顺序', async () => {
  const f = fixture();
  await f.flush();
  expect(document.querySelectorAll('#accountsToolbarV2 button')).toHaveLength(37);
  expect(quick()).toEqual(quickIds);
  expect(
    Array.from(document.querySelectorAll('#accountsMoreActionsV2 .toolbar-overflow-section-title')).map(
      (node) => node.textContent,
    ),
  ).toEqual(ACCOUNT_TOOLBAR_SECTIONS);
  expect(
    Array.from(document.querySelectorAll('#accountsGlobalToolsV2 .toolbar-overflow-section-title')).map(
      (node) => node.textContent,
    ),
  ).toEqual(ACCOUNT_GLOBAL_TOOL_SECTIONS);
  expect(menuIds()).toEqual(
    ACCOUNT_TOOLBAR_SECTIONS.map((section) =>
      ACCOUNT_TOOLBAR_BUTTONS.filter((item) => item.scope === 'batch' && item.section === section).map(
        (item) => item.id,
      ),
    ),
  );
  expect(toolMenuIds()).toEqual(
    ACCOUNT_GLOBAL_TOOL_SECTIONS.map((section) =>
      ACCOUNT_TOOLBAR_BUTTONS.filter((item) => item.scope === 'global' && item.section === section).map(
        (item) => item.id,
      ),
    ),
  );
  expect(
    ACCOUNT_TOOLBAR_BUTTONS.map(({ id, action, selection, feature }) => [id, action, selection, feature]),
  ).toEqual(expectedActions);
  expect(ACCOUNT_TOOLBAR_BUTTONS.map((item) => item.label)).toEqual([
    '查活',
    '查套餐',
    '刷新AT',
    '补全账号',
    '重跑注册',
    '补Codex',
    '补密码',
    '修改密码',
    '重置密码',
    '补2FA',
    '改2FA',
    '换绑邮箱',
    '同步C2A',
    '传sub2',
    '导CPA',
    '加入Team',
    '加入贩卖区',
    '已选建批',
    '复制邮箱',
    '复制密码',
    '复制密钥',
    '复制AT',
    '复制整行',
    '下载TXT',
    '下载会话',
    '归档选中',
    '标记失效',
    '解除失效',
    '停Codex',
    '删除选中',
    '筛选建批',
    '清理已废',
  ]);
  for (const item of ACCOUNT_TOOLBAR_BUTTONS) {
    expect(document.querySelectorAll(`#${item.id}`)).toHaveLength(1);
    expect(accountActionButton(item.action)).toBe(button(item.id));
    expect(button(item.id).textContent).toBe(item.label);
    expect(button(item.id).title).toBe(item.title);
    expect(item.className === 'jobs-tb-btn' || item.className === 'jobs-tb-btn jobs-tb-btn--danger').toBe(
      true,
    );
  }
});

it('快捷入口固定五项且点击不读取、写入或监听历史 localStorage', async () => {
  const f = fixture();
  await f.flush();
  const getItem = vi.spyOn(Storage.prototype, 'getItem');
  const setItem = vi.spyOn(Storage.prototype, 'setItem');
  const addEventListener = vi.spyOn(window, 'addEventListener');
  const target = shortcut('btnCopySelectedTokensV2');
  target.click();
  await flushPromises();
  expect(accountActionButton('copySelectedAccountTokens', target)).toBe(target);
  expect(accountActionButton('unknown')).toBeNull();
  expect(f.invoke).toHaveBeenCalledWith('copySelectedAccountTokens', f.context, target);
  expect(getItem).not.toHaveBeenCalledWith('turb_account_action_usage_v1');
  expect(setItem).not.toHaveBeenCalledWith('turb_account_action_usage_v1', expect.any(String));
  expect(addEventListener).not.toHaveBeenCalledWith('storage', expect.any(Function));
  expect(quick()).toEqual(quickIds);
  getItem.mockRestore();
  setItem.mockRestore();
  addEventListener.mockRestore();
});

it('selection、pending、能力和归档恢复状态保持', async () => {
  const f = fixture(0);
  await f.flush();
  button('btnCopySelectedEmailsV2').click();
  expect(f.invoke).not.toHaveBeenCalled();
  for (const id of [
    'btnBulkFromAccountFilters',
    'btnBulkFromSelectedAccounts',
    'btnDeleteDeactivatedAccounts',
  ])
    expect(button(id).disabled).toBe(false);
  await wrapper!.setProps({
    state: { selectedCount: 2, archived: true, pending: { downloadSelectedAccountSessions: true } },
    capabilities: { live_check: { enabled: false, reason: '无驱动' } },
  });
  expect(button('btnArchiveSelectedAccountsV2').textContent).toBe('恢复选中');
  expect(button('btnArchiveSelectedAccountsV2').title).toBe('解除选中账号的归档标记');
  expect(button('btnDownloadSelectedSessionsV2').disabled).toBe(true);
  expect(button('btnCheckSelectedLiveV2').getAttribute('aria-disabled')).toBe('true');
  expect(button('btnCheckSelectedLiveV2').title).toBe('不可用：无驱动');
  button('btnCheckSelectedLiveV2').click();
  button('btnDownloadSelectedSessionsV2').click();
  expect(f.invoke).not.toHaveBeenCalled();
});

it('含已归档和未归档账号的列表提供两个独立按钮，传递点击时选中的账号', async () => {
  const f = fixture();
  expect(button('btnRestoreSelectedAccountsV2')).toBeNull();
  await wrapper!.setProps({ state: { selectedCount: 2, archived: false, mixedArchive: true } });
  const restore = button('btnRestoreSelectedAccountsV2');
  expect(accountActionButton('restoreSelectedAccounts')).toBe(restore);
  expect(restore.textContent).toBe('解除选中归档');
  expect(button('btnArchiveSelectedAccountsV2').textContent).toBe('归档选中');
  restore.click();
  await f.flush();
  expect(f.invoke).toHaveBeenCalledWith('restoreSelectedAccounts', f.context, restore);
  await wrapper!.setProps({ state: { selectedCount: 0, archived: false, mixedArchive: true } });
  expect(restore.disabled).toBe(true);
});

it('传递捕获的上下文和触发器，并在 pending 期间拒绝重复点击', async () => {
  const f = fixture();
  await f.flush();
  const pending = deferred<void>();
  f.invoke.mockReturnValue(pending.promise);
  const target = button('btnCopySelectedEmailsV2');
  target.click();
  await flushPromises();
  target.click();
  expect(f.invoke).toHaveBeenCalledTimes(1);
  expect(f.invoke).toHaveBeenCalledWith('copySelectedAccountEmails', f.context, target);
  expect(f.getContext).toHaveBeenCalledTimes(1);
  await wrapper!.setProps({ state: { selectedCount: 3, archived: false } });
  expect(target.disabled).toBe(true);
  pending.resolve();
  await flushPromises();
  expect(target.disabled).toBe(false);
});

it('菜单和快捷入口共用同一操作的 pending 保护', async () => {
  const f = fixture();
  await f.flush();
  const pending = deferred<void>();
  f.invoke.mockReturnValue(pending.promise);
  const id = 'btnCopySelectedTokensV2';
  shortcut(id).click();
  await flushPromises();
  expect(button(id).disabled).toBe(true);
  button(id).click();
  expect(f.invoke).toHaveBeenCalledTimes(1);
  pending.resolve();
  await flushPromises();
  button(id).click();
  await flushPromises();
  expect(f.invoke).toHaveBeenCalledTimes(2);
});

it('保留 page-level 错误边界、卸载清理和 Escape 收起焦点恢复', async () => {
  const f = fixture();
  await f.flush();
  f.invoke.mockRejectedValue(new Error('上下文已失效'));
  button('btnBulkFromAccountFilters').click();
  await flushPromises();
  expect(f.notify).toHaveBeenCalledWith('上下文已失效');
  const menu = document.getElementById('accountsMoreActionsV2') as HTMLDetailsElement;
  menu.open = true;
  const target = button('btnCheckSelectedLiveV2');
  target.focus();
  target.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  expect(menu.open).toBe(false);
  expect(document.activeElement).toBe(menu.querySelector('summary'));
  const tools = document.getElementById('accountsGlobalToolsV2') as HTMLDetailsElement;
  tools.open = true;
  const toolTarget = button('btnBulkFromAccountFilters');
  toolTarget.focus();
  toolTarget.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  expect(tools.open).toBe(false);
  expect(document.activeElement).toBe(tools.querySelector('summary'));
  wrapper!.unmount();
  wrapper = undefined;
  expect(document.querySelectorAll('#accountsToolbarV2 button')).toHaveLength(0);
});

it('菜单点击动作立即收起，点击标题区域以外的空白不触发操作', async () => {
  const f = fixture();
  await f.flush();
  for (const [menuId, buttonId] of [
    ['accountsMoreActionsV2', 'btnCopySelectedEmailsV2'],
    ['accountsGlobalToolsV2', 'btnBulkFromAccountFilters'],
  ]) {
    const menu = document.getElementById(menuId) as HTMLDetailsElement;
    menu.open = true;
    menu.querySelector<HTMLElement>('.toolbar-overflow-section-title')!.click();
    expect(menu.open).toBe(true);
    button(buttonId).click();
    expect(menu.open).toBe(false);
    menu.open = true;
    document.body.click();
    expect(menu.open).toBe(false);
  }
  expect(f.invoke).toHaveBeenCalledTimes(2);
});

it('宿主与工具栏按同一动作查找按钮，能力限制与忙碌提示沿用实际触发器', async () => {
  const f = fixture();
  await f.flush();
  const source = readFileSync('../webui/static/js/pages/accounts/mount-dependencies.js', 'utf8');
  const createDependencies = runInNewContext(
    accountHelperSource('action-dispatch.js') + source + '\ncreateAccountMountDependencies',
    {
      window,
      CAPABILITIES: {},
      createAccountVuePresentation: vi.fn(),
      _accountDetailMarkup: vi.fn(),
      applyFeatureGates: vi.fn(),
    },
  );
  const instance = { setToolbarBusyLabel: vi.fn(), syncToolbarPending: vi.fn() };
  const {
    actionDependencies: actions,
    c2aDependencies: c2a,
    emailChangeDependencies: email,
  } = createDependencies({
    instance,
    actionButton: accountActionButton,
  });
  expect(email.fallbackFocus()).toBe(button('btnEmailChangeSelectedV2'));
  const live = button('btnCheckSelectedLiveV2');
  live.setAttribute('aria-disabled', 'true');
  expect(actions.canInvoke('checkSelectedLive', null)).toBe(false);
  const trigger = document.createElement('button');
  trigger.textContent = '检查';
  expect(actions.canInvoke('checkSelectedLive', trigger)).toBe(true);
  const restore = actions.beginBusy('checkSelectedLive', trigger, '检查中');
  expect(trigger.disabled).toBe(true);
  expect(trigger.textContent).toBe('检查中');
  restore();
  expect(trigger.disabled).toBe(false);
  expect(trigger.textContent).toBe('检查');
  const stop = c2a.beginBusy(null, '提交中');
  expect(instance.setToolbarBusyLabel).toHaveBeenCalledWith('reimportSelectedC2a', '提交中');
  stop();
  expect(instance.setToolbarBusyLabel).toHaveBeenLastCalledWith('reimportSelectedC2a');
  expect(instance.syncToolbarPending).toHaveBeenCalledTimes(2);
});
