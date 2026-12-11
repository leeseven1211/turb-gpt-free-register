// 账号操作按钮（事件委托）
async function copyOneAccountTotp(id, btn, context = null) {
  context = captureAccountActionContext(context, [id]);
  if (!window.AccountsPage?.isReady?.()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('account-totp-copy', context, btn);
}

async function copyOneAccountSecret(id, field, btn, context = null) {
  context = captureAccountActionContext(context, [id]);
  if (!window.AccountsPage?.isReady?.()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction(`account-copy-secret:${field}`, context, btn);
}

async function setupOneAccount(id, btn, context = null) {
  context = captureAccountActionContext(context, [id]);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('account-setup', context, btn);
}

async function runOneAccountAction(id, action, btn, context = null) {
  context = captureAccountActionContext(context, [id]);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('account-action:' + action, context, btn);
}

async function stopOneAccountCodex(email, btn, context = null) {
  context = captureAccountActionContext(context);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('codex-stop', context, btn);
}

async function resetOneAccountCodex(email, btn, context = null) {
  context = captureAccountActionContext(context);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('codex-reset-retrying', context, btn);
}

async function retryOneAccountCodex(email, btn, context = null) {
  context = captureAccountActionContext(context);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('codex-retry', context, btn);
}

// Navigation retains its archived preference and delegates the active query.
async function applyAccountsArchivedFilter(on) {
  SHOW_ARCHIVED_ACCOUNTS = !!on;
  window.AccountsPage?.setArchived(SHOW_ARCHIVED_ACCOUNTS);
}

async function copySelectedAccountLines(context = null) {
  context = captureAccountActionContext(context);
  if (!window.AccountsPage?.isReady?.()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('copySelectedAccountLines', context);
}

async function copySelectedAccountPasswords(context = null) {
  context = captureAccountActionContext(context);
  if (!window.AccountsPage?.isReady?.()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('copySelectedAccountPasswords', context);
}

async function copySelectedAccountTotpSecrets(context = null) {
  context = captureAccountActionContext(context);
  if (!window.AccountsPage?.isReady?.()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('copySelectedAccountTotpSecrets', context);
}

async function copySelectedAccountEmails(context = null) {
  context = captureAccountActionContext(context);
  if (!window.AccountsPage?.isReady?.()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('copySelectedAccountEmails', context);
}

async function downloadSelectedAccountTxt(context = null) {
  context = captureAccountActionContext(context);
  if (!window.AccountsPage?.isReady?.()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('downloadSelectedAccountTxt', context);
}

async function downloadSelectedAccountSessions(context = null) {
  context = captureAccountActionContext(context);
  if (!window.AccountsPage?.isReady?.()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('downloadSelectedAccountSessions', context);
}

async function downloadSelectedCpa(context = null) {
  context = captureAccountActionContext(context);
  if (!window.AccountsPage?.isReady?.()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('downloadSelectedCpa', context);
}

async function checkOnePlan(id, btn, context = null) {
  context = captureAccountActionContext(context, [id]);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('plan-check', context, btn);
}

async function uploadSelectedCodexSub2(context = null) {
  context = captureAccountActionContext(context);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('uploadSelectedCodexSub2', context, null);
}

function openC2aReimportConfirm(ids, trigger, context = null) {
  context = captureAccountActionContext(context, ids);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.openC2a(context, trigger);
}
function reimportSelectedC2a(event, context = null) {
  context = captureAccountActionContext(context);
  const button = event?.currentTarget || document.getElementById('btnReimportSelectedC2aV2');
  if (button?.disabled) return;
  return openC2aReimportConfirm(accountActionIds(context), button, context);
}
function closeC2aReimportConfirm(returnValue = 'cancel', options = {}) { return window.AccountsPage?.closeC2a(returnValue, options); }
function submitC2aReimport() { return window.AccountsPage?.submitC2a(); }
function showC2aReimportResult(result) { return window.AccountsPage?.showC2aResult(result); }
function openC2aReimportTasks(items = []) { return window.AccountsPage?.openC2aTasks(items); }

async function checkSelectedPlans(context = null) {
  context = captureAccountActionContext(context);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('checkSelectedPlans', context, null);
}



async function checkOneDeactivationMail(id, btn, context = null) {
  context = captureAccountActionContext(context, [id]);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('deactivation-mail-check', context, btn);
}

async function checkSelectedDeactivationMail(context = null) {
  context = captureAccountActionContext(context);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('checkSelectedDeactivationMail', context, null);
}

function accountBulkQueueReasons(result) {
  const reasons = [...(result.skipped || []), ...(result.failed || [])]
    .map(item => String(item.reason || item.error || '').replace(/\s+/g, ' ').trim())
    .filter(Boolean);
  if (!reasons.length) return '';
  const details = reasons.slice(0, 3).map(reason => reason.length > 80 ? `${reason.slice(0, 80)}…` : reason);
  return `；${details.join('；')}${reasons.length > 3 ? `；另有 ${reasons.length - 3} 条原因` : ''}`;
}

async function checkSelectedLive(idsArg = null, btnArg = null, context = null) {
  context = captureAccountActionContext(context, idsArg);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('checkSelectedLive', context, btnArg);
}

async function refreshSelectedToken(idsArg = null, btnArg = null, context = null) {
  context = captureAccountActionContext(context, idsArg);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('refreshSelectedToken', context, btnArg);
}

async function deleteAccount(id, email, btn, context = null) {
  context = captureAccountActionContext(context, [id]);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('account-delete', context, btn);
}

async function setAccountsEmailInvalid(idsArg = null, invalid = true, btn = null, context = null) {
  context = captureAccountActionContext(context, idsArg);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('setAccountsEmailInvalid:' + (invalid ? '1' : '0'), context, btn);
}

async function restoreDeactivatedAccount(id, btn, context = null) {
  context = captureAccountActionContext(context, [id]);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('account-restore', context, btn);
}

async function archiveOneAccount(id, archived, btn, context = null) {
  context = captureAccountActionContext(context, [id]);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('account-archive:' + (archived ? '1' : '0'), context, btn);
}

async function archiveSelectedAccounts(context = null) {
  context = captureAccountActionContext(context);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('archiveSelectedAccounts', context, null);
}

async function deleteSelectedAccounts(context = null) {
  context = captureAccountActionContext(context);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('deleteSelectedAccounts', context, null);
}

async function stopSelectedCodex(context = null) {
  context = captureAccountActionContext(context);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('stopSelectedCodex', context, null);
}

async function retrySelectedCodex(context = null) {
  context = captureAccountActionContext(context);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('retrySelectedCodex', context, null);
}

async function setupSelectedAccounts(context = null) {
  context = captureAccountActionContext(context);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('setupSelectedAccounts', context, null);
}

function openBulkEmailChangeForSelectedAccounts(event, context = null) {
  context = captureAccountActionContext(context);
  return openBulkEmailChangeModal(accountActionIds(context), event?.currentTarget || null, context);
}

async function runSelectedAccountAction(action, label, taskType, context = null) {
  context = captureAccountActionContext(context);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction(({password:'addPasswordSelectedAccounts',twofa:'addTwofaSelectedAccounts',password_change:'changePasswordSelectedAccounts',twofa_change:'changeTwofaSelectedAccounts',complete:'completeSelectedAccounts'})[action], context, null);
}
function addPasswordSelectedAccounts(context = null) { return runSelectedAccountAction('password', '补密码', 'password_setup', context); }
function addTwofaSelectedAccounts(context = null) { return runSelectedAccountAction('twofa', '补 2FA', 'twofa_setup', context); }
function changePasswordSelectedAccounts(context = null) { return runSelectedAccountAction('password_change', '修改密码', 'password_change', context); }
function changeTwofaSelectedAccounts(context = null) { return runSelectedAccountAction('twofa_change', '修改 2FA', 'twofa_change', context); }
function completeSelectedAccounts(context = null) { return runSelectedAccountAction('complete', '补全账号', 'account_completion', context); }

function showAccountRegistrationRetryResult(result, context = null, open = items => openAccountRegistrationRetryTasks(items, context)) {
  return window.AccountsPage?.showRegistrationResult(result, context, open);
}

function openAccountRegistrationRetryTasks(items = [], context = null) {
  const single = items.length === 1 ? items[0] : null;
  context = captureAccountActionContext(context, single ? [single.account_id] : null);
  const account = single && !single.email ? accountActionRow(single.account_id, context) : null;
  const taskId = single?.task_id || single?.operation_task_id;
  window.TaskCenter.open({filters: {target: single?.email || account?.email || ''},
    taskId: taskId ? Number(taskId) : undefined, runId: single?.run_id ? Number(single.run_id) : null})
    .then(() => { if (!taskId && single?.job_id) openLog(Number(single.job_id)); });
}

async function retryAccountRegistration(idsArg = null, btnArg = null, context = null) {
  context = captureAccountActionContext(context, idsArg);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('retryAccountRegistration', context, btnArg);
}

async function copySelectedAccountTokens(context = null) {
  context = captureAccountActionContext(context);
  if (!window.AccountsPage?.isReady?.()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('copySelectedAccountTokens', context);
}


// Vue passes an action descriptor and immutable public data. No fake event,
// selection injection, or request-time lookup of the legacy account array.
function deleteDeactivatedAccounts(context = null) {
  context = captureAccountActionContext(context);
  if (!context || !window.AccountsPage?.isReady()) { showToast('账号列表正在加载，请稍后重试'); return; }
  return window.AccountsPage.invokeAction('deleteDeactivatedAccounts', context);
}
