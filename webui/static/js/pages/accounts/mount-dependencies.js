// 所有实例与可见性读取都委托原桥接闭包，挂载依赖不持有页面状态。
function createAccountMountDependencies(bridgeState) {
  const selectionChanged = () => bridgeState.instance?.syncToolbarPending();
  const pollStatuses = () => bridgeState.instance?.pollStatuses();
  const {refresh, actionButton} = bridgeState;
  function beginBusy(action, trigger, label) {
    const button = actionButton(action, trigger);
    // Vue 密码列根据行操作和页面状态设置按钮禁用属性。
    if (action === 'account-copy-secret:account_password' && button?.closest('.ac-password-cell')) return;
    const old = button?.textContent;
    const managed = Boolean(button?.closest?.('#accountsToolbarV2'));
    if (managed) bridgeState.instance?.setToolbarBusyLabel(action, label);
    else if (button) { button.disabled = true; if (label) button.textContent = label; }
    return () => {
      if (managed) bridgeState.instance?.setToolbarBusyLabel(action);
      else if (button) { if (old != null) button.textContent = old; button.disabled = false; }
      selectionChanged();
      applyFeatureGates();
    };
  }
  return {
    query: window.AccountQuery,
    capabilities: CAPABILITIES.features || {},
    presentation: createAccountVuePresentation(),
    detailPresentation: {renderBody: _accountDetailMarkup, sourceLabel: value => facetLabel('source', value)},
    syncModalScrollLock: () => updateModalScrollLock(),
    emailChangeDependencies: {
      notify: (message, options) => showToast(message, options), refreshAccounts: refresh,
      openTasks: options => window.TaskCenter.open(options),
      openTask: (id, runId) => openAccountTaskLog(id, runId),
      syncModalScrollLock: () => updateModalScrollLock(), fallbackFocus: () => actionButton('openBulkEmailChangeForSelectedAccounts'),
    },
    c2aDependencies: {
      notify: (message, options) => showToast(message, options), refreshAccounts: refresh,
      selectionChanged,
      openTasks: options => window.TaskCenter.open(options),
      beginBusy: (trigger, label) => beginBusy('reimportSelectedC2a', trigger, label),
    },
    actionDependencies: {
      notify: (message, options) => showToast(message, options), confirm: message => confirm(message),
      clipboard: (text, feedback) => copyText(text, feedback), reloadCodex: () => loadCodex(),
      setup: {
        refresh, pollStatuses,
        operationWorkers: () => getAccountOperationWorkers(), openTasks: options => window.TaskCenter.open(options), openLog: id => openLog(id),
        openTask: (id, runId) => openAccountTaskLog(id, runId),
        showRegistrationResult: (result, context, open) => bridgeState.owner().showRegistrationResult(result, context, open),
      },
      local: {
        prompt: (message, initial) => prompt(message, initial), refresh, refreshSummary: () => loadSummary(),
        removeAcknowledgedSelection: accountActionRemoveAcknowledged,
        clearSelection: () => bridgeState.instance?.clearSelection(), selectionChanged,
      },
      queued: {
        refresh, pollStatuses,
        refreshSummary: () => loadSummary(), operationWorkers: () => getAccountOperationWorkers(),
        configuredLiveCheckDriver: () => configuredLiveCheckDriver(), readConfig: () => apiCached('/api/config', {}, 30000), fallbackConfig: () => CONFIG,
        openLiveLog: email => openLiveLog(email), openAccountTaskLog: (id, runId) => openAccountTaskLog(id, runId),
        openTasks: options => window.TaskCenter.open(options),
        openReceiptTask: (taskId, runId) => window.TaskCenter.open({taskId, runId}),
        getRowSnapshot: id => bridgeState.instance?.getRowSnapshot(id), isOwnerActive: () => bridgeState.visible && !document.hidden,
        clearScheduled: handle => clearTimeout(handle),
        updateBusyLabel: (action, trigger, label) => { const button = actionButton(action, trigger); if(button?.closest?.('#accountsToolbarV2')) bridgeState.instance?.setToolbarBusyLabel(action,label);else if(button) button.textContent = label; },
      },
      canInvoke: (action, trigger) => {
        const button = actionButton(action, trigger);
        return !button || (!button.disabled && button.getAttribute('aria-disabled') !== 'true' && !button.classList.contains('feature-unavailable'));
      },
      beginBusy,
    },
    callbacks: {
      notify: (message, options) => showToast(message, options),
      invoke: invokeAccountAction,
      onStateChange: selectionChanged,
      afterRender: () => { applyFeatureGates(); syncAccountsVueTooltip(); },
      closeConsumers: () => closeAccountsVueTooltip(),
    },
  };
}
