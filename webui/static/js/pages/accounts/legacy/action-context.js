// Explicit action data stays separate from DOM triggers and the legacy globals.
function accountActionOwner() {
  const owner = window.AccountsPage;
  return owner && owner.isReady?.() ? owner : null;
}
function freezeAccountActionValue(value) {
  if (value && typeof value === 'object') {
    Object.values(value).forEach(freezeAccountActionValue);
    Object.freeze(value);
  }
  return value;
}
function captureAccountActionContext(context = null, ids = null) {
  const supplied = context && Array.isArray(context.accountIds) ? context : null;
  const owner = accountActionOwner();
  const source = supplied || (owner ? owner.getActionContext(ids ? {ids: ids.map(String)} : undefined) : null);
  if (!source) return null;
  const allowed = new Set(source.accountIds.map(String));
  const accountIds = ids ? [...new Set(ids.map(String))].filter(id => allowed.has(id)) : source.accountIds.map(String);
  const wanted = new Set(accountIds);
  // Explicitly whitelist public data; never copy the trigger or a Vue proxy.
  return freezeAccountActionValue(JSON.parse(JSON.stringify({
    accountIds, expectedEmails: Object.fromEntries(Object.entries(source.expectedEmails || {}).filter(([id]) => wanted.has(id))),
    querySnapshot: source.querySnapshot, archived: source.archived,
    rowHints: (source.rowHints || []).filter(row => wanted.has(String(row.id))),
  })));
}
function accountActionIds(context, ids = null) {
  return context ? context.accountIds.map(Number) : Array.from(ids || []).map(Number);
}
function accountActionRow(id, context) {
  return context?.rowHints.find(row => String(row.id) === String(id));
}
function accountActionRefresh(context = null) {
  const owner = accountActionOwner();
  return owner ? owner.refresh() : context ? Promise.resolve() : loadAccounts();
}
function accountActionPollStatuses(context = null) {
  const owner = accountActionOwner();
  return owner ? owner.pollStatuses() : context ? Promise.resolve() : pollAccountPlanStatuses();
}
function accountActionSelectionUi(context = null) {
  if (!context || accountActionOwner()) updateAccountSelectionUi();
}
function accountActionRemoveAcknowledged(ids, context = null) {
  const requested = context ? new Set(context.accountIds) : null;
  const acknowledged = [...new Set(ids.map(String))].filter(id => !requested || requested.has(id));
  const owner = accountActionOwner();
  if (owner) owner.removeAcknowledgedSelection(acknowledged);
}

function accountActionClearSelection(context = null) {
  const owner = accountActionOwner();
  if (owner) owner.clearSelection();
}
