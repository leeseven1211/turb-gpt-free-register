// 导航离开账号页时关闭 Vue 持有的弹窗。
function closeAccountDetail(restoreFocus = true) {
  window.AccountsPage?.closeDetail(restoreFocus !== false);
}
function closeEmailChangeModal(options = {}) {
  return window.AccountsPage?.closeEmailChange(options);
}
function accountRegistrationDriverLabel(value) {
  const key = String(value || '').trim().toLowerCase();
  const labels = window.AccountFilterMetadata.fields.registration_driver.labels;
  return Object.hasOwn(labels, key) ? labels[key] : labels.unknown;
}
function _accountEmailInvalidBadge(r) {
  if (r.email_invalid !== true) return '';
  const detail = [r.email_invalid_reason || '该账号关联邮箱已标记失效', r.email_invalid_at ? `标记时间：${r.email_invalid_at}` : ''].filter(Boolean).join('；');
  return `<span class="pill status-failed account-email-invalid-badge" title="${esc(detail)}">邮箱失效</span>`;
}
function _htmlText(html) {
  const div = document.createElement('div');
  div.innerHTML = String(html || '');
  div.querySelectorAll('button, svg').forEach(node => node.remove());
  return (div.textContent || '').replace(/\s+/g, ' ').trim();
}

function createAccountVuePresentation() {
  return {
    cells: {token: _tokenCellV2, account_status: _accountStatusCellV2,
      quota: _quotaCell, promotion: _promotionCell, totp: _totpCellV2, risk: _deactivationMailCell,
      time: _accountTimesCellV2},
    passwordAuthDisplay: _accountPasswordAuthDisplay,
    plan: _planCell, codex: _codexCellV2, menu: _accountsV2MoreMenu,
    compactStatus: compactAccountStatus, codexDisplay: accountCodexDisplay,
    healthDisplay: accountHealthDisplay, statusLines: accountStatusLines, detailMarkup: _accountDetailMarkup,
    emailInvalidBadge: _accountEmailInvalidBadge, registrationDriverLabel: accountRegistrationDriverLabel,
    facetLabel, escape: esc, short, htmlText: _htmlText,
  };
}
