// 只从选区移除本次提交且收到成功回执的账号。
function accountActionRemoveAcknowledged(ids, context) {
  const requested = new Set(context.accountIds);
  const acknowledged = [...new Set(ids.map(String))].filter(id => requested.has(id));
  window.AccountsPage?.removeAcknowledgedSelection(acknowledged);
}

// 仅处理跨页面动作和宿主复制缓存，不回调账号页再次派发。
function invokeAccountAction(action, context) {
  if (!Array.isArray(context?.accountIds)) throw new Error('账号动作上下文不可用，请刷新后重试');
  if (action === 'addSelectedAccountsToSales') {
    const ids = context.accountIds.map(Number);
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
  if (action === 'bulk-from-account-filters' || action === 'bulk-from-selected-accounts') {
    return BulkTasks.fromAccounts(action === 'bulk-from-selected-accounts', 'plan_check', {
      ids: [...context.accountIds], query: context.querySnapshot,
    });
  }
  const id = context.accountIds[0];
  if (!id) { showToast('请先选择账号'); return; }
  if (action === 'account-task-history') {
    return window.TaskCenter.open({filters: {target: context.expectedEmails[id] || ''}});
  }
  if (action.startsWith('copy-id:')) return copyText(copyStore.get(action.slice('copy-id:'.length)));
  throw new Error(`未支持的账号动作：${action.split(':', 1)[0]}`);
}
