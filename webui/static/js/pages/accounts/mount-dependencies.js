// 所有实例与可见性读取都委托原桥接闭包，挂载依赖不持有页面状态。
function createAccountMountDependencies(bridgeState) {
  return {
    query: window.AccountQuery,
    capabilities: CAPABILITIES.features || {},
    presentation: createAccountVuePresentation(),
    detailPresentation: {renderBody: _accountDetailMarkup, sourceLabel: value => facetLabel('source', value)},
    syncModalScrollLock: () => updateModalScrollLock(),
    emailChangeDependencies: {
      notify: (message, options) => showToast(message, options), refreshAccounts: context => accountActionRefresh(context),
      openTasks: options => window.TaskCenter.open(options),
      openTask: (id, runId) => openAccountTaskLog(id, runId),
      syncModalScrollLock: () => updateModalScrollLock(), fallbackFocus: () => document.getElementById('btnEmailChangeSelectedV2'),
    },
    c2aDependencies: {
      notify: (message, options) => showToast(message, options), refreshAccounts: context => accountActionRefresh(context),
      selectionChanged: context => accountActionSelectionUi(context),
      openTasks: options => window.TaskCenter.open(options),
      beginBusy: (trigger, label) => {
        const button = trigger || document.getElementById('btnReimportSelectedC2aV2'), old = button?.textContent;
        const managed = Boolean(button?.closest?.('#accountsToolbarV2'));
        if (managed) bridgeState.instance?.setToolbarBusyLabel('reimportSelectedC2a',label);
        else if (button) {button.disabled = true; button.textContent = label;}
        return () => {if(managed)bridgeState.instance?.setToolbarBusyLabel('reimportSelectedC2a');else if(button){button.textContent = old;button.disabled = false;} updateAccountSelectionUi(); applyFeatureGates();};
      },
    },
    actionDependencies: {
      notify: (message, options) => showToast(message, options), confirm: message => confirm(message),
      clipboard: (text, feedback) => copyText(text, feedback), reloadCodex: () => loadCodex(),
      setup: {
        refresh: context => accountActionRefresh(context), pollStatuses: context => accountActionPollStatuses(context),
        operationWorkers: () => getAccountOperationWorkers(), openTasks: options => window.TaskCenter.open(options), openLog: id => openLog(id),
        openTask: (id, runId) => openAccountTaskLog(id, runId),
        showRegistrationResult: (result, context, open) => bridgeState.owner().showRegistrationResult(result, context, open),
      },
      local: {
        prompt: (message, initial) => prompt(message, initial), refresh: context => accountActionRefresh(context), refreshSummary: () => loadSummary(),
        removeAcknowledgedSelection: (ids, context) => accountActionRemoveAcknowledged(ids, context),
        clearSelection: context => accountActionClearSelection(context), selectionChanged: context => accountActionSelectionUi(context),
      },
      queued: {
        refresh: context => accountActionRefresh(context), pollStatuses: context => accountActionPollStatuses(context),
        refreshSummary: () => loadSummary(), operationWorkers: () => getAccountOperationWorkers(),
        configuredLiveCheckDriver: () => configuredLiveCheckDriver(), readConfig: () => apiCached('/api/config', {}, 30000), fallbackConfig: () => CONFIG,
        openLiveLog: email => openLiveLog(email), openAccountTaskLog: (id, runId) => openAccountTaskLog(id, runId),
        openTasks: options => window.TaskCenter.open(options),
        openReceiptTask: (taskId, runId) => window.TaskCenter.open({taskId, runId}),
        getRowSnapshot: id => bridgeState.instance?.getRowSnapshot(id), isOwnerActive: () => bridgeState.visible && !document.hidden,
        clearScheduled: handle => clearTimeout(handle),
        updateBusyLabel: (action, trigger, label) => { const button = bridgeState.actionButton(action, trigger); if(button?.closest?.('#accountsToolbarV2')) bridgeState.instance?.setToolbarBusyLabel(action,label);else if(button) button.textContent = label; },
      },
      canInvoke: (action, trigger) => {
        const button = bridgeState.actionButton(action, trigger);
        return !button || (!button.disabled && button.getAttribute('aria-disabled') !== 'true' && !button.classList.contains('feature-unavailable'));
      },
      beginBusy: (action, trigger, label) => {
        const button = bridgeState.actionButton(action, trigger);
        // Vue 密码列根据行操作和页面状态设置按钮禁用属性。
        if (action === 'account-copy-secret:account_password' && button?.closest('.ac-password-cell')) return;
        const old = button?.textContent;
        const managed = Boolean(button?.closest?.('#accountsToolbarV2'));
        if (managed) bridgeState.instance?.setToolbarBusyLabel(action,label);
        else if (button) { button.disabled = true; if (label) button.textContent = label; }
        return () => {
          if (managed) bridgeState.instance?.setToolbarBusyLabel(action);
          else if (button) { if (old != null) button.textContent = old; button.disabled = false; }
          bridgeState.instance?.syncToolbarPending(); updateAccountSelectionUi(); applyFeatureGates();
        };
      },
    },
    callbacks: {
      notify: (message, options) => showToast(message, options),
      invoke: (action, context, trigger) => invokeAccountAction(action, context, trigger),
      onStateChange: state => updateAccountSelectionUi(null, state),
      afterRender: () => { applyFeatureGates(); syncAccountsVueTooltip(); },
      closeConsumers: () => closeAccountsVueTooltip(),
    },
  };
}
