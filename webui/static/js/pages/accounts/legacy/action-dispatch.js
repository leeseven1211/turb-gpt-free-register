function invokeAccountAction(action, suppliedContext, trigger = null) {
  const context = captureAccountActionContext(suppliedContext);
  if (!context) throw new Error('账号动作上下文不可用，请刷新后重试');
  if (window.AccountsPage?.isActionSupported?.(action)) return window.AccountsPage.invokeAction(action, context, trigger);
  const ids = accountActionIds(context);
  const id = ids[0];
  const email = context.expectedEmails[String(id)] || '';
  const separator = action.indexOf(':');
  const name = separator < 0 ? action : action.slice(0, separator);
  const value = separator < 0 ? '' : action.slice(separator + 1);
  if (name === 'addSelectedAccountsToSales') {
    if (!ids.length) { showToast('请先选择账号'); return; }
    return api('/api/sales/items/add', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({source_id: 'local', account_ids: ids}),
    }).then(result => {
      if (result.ok !== true || !Array.isArray(result.items)) throw new Error(result.error || '加入贩卖区的回执无效');
      accountActionRemoveAcknowledged(result.items
        .filter(item => !item.error_code && ['for_sale', 'listed', 'sold'].includes(item.status))
        .map(item => item.account_id), context);
      const added = Number(result.success_count || 0);
      const failed = Number(result.failed_count || 0);
      const detail = result.items.find(item => item.status === 'failed');
      showToast(failed
        ? `已加入 ${added} 个，失败 ${failed} 个${detail?.message ? `：${detail.message}` : ''}`
        : `已加入 ${added} 个账号，可在贩卖区查看`);
      setModuleView('accounts', 'sales');
      return window.SalesPage?.refresh();
    });
  }
  if (name === 'bulk-from-account-filters' || name === 'bulk-from-selected-accounts') return BulkTasks.fromAccounts(name === 'bulk-from-selected-accounts', 'plan_check', {ids:[...context.accountIds],query:context.querySnapshot});
  const bulk = {
    copySelectedAccountTokens, copySelectedAccountLines, copySelectedAccountEmails,
    copySelectedAccountPasswords, copySelectedAccountTotpSecrets,
    downloadSelectedAccountTxt, downloadSelectedAccountSessions, downloadSelectedCpa,
    checkSelectedPlans, uploadSelectedCodexSub2,
    checkSelectedDeactivationMail, setupSelectedAccounts, addPasswordSelectedAccounts,
    addTwofaSelectedAccounts, changePasswordSelectedAccounts, changeTwofaSelectedAccounts,
    completeSelectedAccounts, stopSelectedCodex, retrySelectedCodex,
    archiveSelectedAccounts, deleteSelectedAccounts,
  };
  if (bulk[name]) return bulk[name](context);
  if (name === 'checkSelectedLive') return checkSelectedLive(null, trigger, context);
  if (name === 'refreshSelectedToken') return refreshSelectedToken(null, trigger, context);
  if (name === 'retryAccountRegistration') return retryAccountRegistration(null, trigger, context);
  if (name === 'reimportSelectedC2a') return openC2aReimportConfirm(ids, trigger, context);
  if (name === 'openBulkEmailChangeForSelectedAccounts') return openBulkEmailChangeModal(ids, trigger, context);
  if (name === 'setAccountsEmailInvalid') return setAccountsEmailInvalid(null, value !== '0', trigger, context);
  if (name === 'deleteDeactivatedAccounts') return deleteDeactivatedAccounts(context);
  if (name === 'joinSelectedAccountsToTeam') {
    if (!context.accountIds.length) { showToast('请先选择账号'); return; }
    return window.AccountsPage?.openTeamJoin?.(context);
  }
  if (!id) { showToast('请先选择账号'); return; }
  if (name === 'account-join-team') return window.AccountsPage?.openTeamJoin?.(context);
  if (name === 'account-setup') return setupOneAccount(id, trigger, context);
  if (name === 'account-action') return runOneAccountAction(id, value, trigger, context);
  if (name === 'account-copy-secret') return copyOneAccountSecret(id, value, trigger, context);
  if (name === 'account-totp-copy') return copyOneAccountTotp(id, trigger, context);
  if (name === 'account-registration-retry') return retryAccountRegistration([id], trigger, context);
  if (name === 'account-registration-task') return openAccountRegistrationRetryTasks([{account_id: id, email, job_id: Number(value)}], context);
  if (name === 'account-email-change') return openEmailChangeModal(id, trigger, context);
  if (name === 'account-live-check') return checkSelectedLive([id], trigger, context);
  if (name === 'account-refresh-token') return refreshSelectedToken([id], trigger, context);
  if (name === 'plan-check') return checkOnePlan(id, trigger, context);
  if (name === 'deactivation-mail-check') return checkOneDeactivationMail(id, trigger, context);
  if (name === 'account-delete') return deleteAccount(id, email, trigger, context);
  if (name === 'account-archive') return archiveOneAccount(id, value === '1', trigger, context);
  if (name === 'account-restore') return restoreDeactivatedAccount(id, trigger, context);
  if (name === 'account-email-invalid') return setAccountsEmailInvalid([id], value === '1', trigger, context);
  if (name === 'account-task-history') return window.TaskCenter.open({filters: {target: email}});
  if (name === 'codex-stop') return stopOneAccountCodex(email, trigger, context);
  if (name === 'codex-reset-retrying') return resetOneAccountCodex(email, trigger, context);
  if (name === 'codex-retry') return retryOneAccountCodex(email, trigger, context);
  if (name === 'copy-id') return copyText(copyStore.get(value));
  throw new Error(`未支持的账号动作：${name}`);
}
