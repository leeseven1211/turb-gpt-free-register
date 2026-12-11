function accountIsDeactivated(account) {
  return ['account_status', 'codex_status', 'codex_credential_state'].some(
    key => String(account?.[key] || '').toLowerCase() === 'deactivated',
  );
}
function getAccountOperationWorkers() {
  const configured = CONFIG.find(item => item.key === 'ACCOUNT_BATCH_WORKERS');
  return Math.max(1, Number(configured?.value ?? ACCOUNT_BATCH_WORKERS) || 3);
}
function configuredLiveCheckDriver() {
  const configured = CONFIG.find(item => item.key === 'ACCOUNT_LIVE_CHECK_DRIVER');
  const value = String(configured?.value ?? '').trim().toLowerCase();
  return value || null;
}
function accountAtRefreshUiSettings(fields = CONFIG) {
  const items = Array.isArray(fields) ? fields : [];
  const driverField = items.find(item => item.key === 'ACCOUNT_AT_REFRESH_DRIVER');
  const driver = String(driverField?.value || 'protocol').trim().toLowerCase() === 'browser_roxy' ? 'browser_roxy' : 'protocol';
  const debugValue = items.find(item => item.key === 'ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED')?.value;
  const debugEnabled = debugValue === true || String(debugValue).trim().toLowerCase() === 'true';
  const requestedVersion = String(items.find(item => item.key === 'OPENAI_PROTOCOL_VERSION')?.value || 'v1').trim().toLowerCase();
  const version = ['v2', 'v3'].includes(requestedVersion) ? requestedVersion : 'v1';
  const label = driverField ? (driver === 'browser_roxy' ? 'Roxy 指纹浏览器' : `协议刷新（${version}）`) : '已保存的刷新驱动';
  const description = driver === 'protocol' && version === 'v3'
    ? `使用${label}先复用该账号有效的登录会话；会话失效或尚未保存时，按实际挑战完成密码、2FA 或邮箱验证，核对账号身份并保存最新 accessToken。`
    : `使用${label}重新登录，按实际挑战完成密码、2FA 或邮箱验证，并保存最新 accessToken。`;
  const debugDescription = debugEnabled ? 'Roxy 刷新调试已开启：实际使用 Roxy 时将显示浏览器并全程抓包；失败保留窗口，可从任务日志查看现场并下载 HAR。' : '';
  return {driver, debugEnabled, label, description, debugDescription, title: description + (debugEnabled ? ' Roxy 调试已开启，失败保留窗口。' : '')};
}

async function loadRuntimeUiSettings() {
  try {
    const settings = await apiCached('/api/ui-settings', {}, 30000);
    ACCOUNT_BATCH_WORKERS = Math.max(1, Number(settings.account_batch_workers) || 3);
  } catch(e) {}
}
function accountListQueryParams() {
  const owner = accountActionOwner();
  if (!owner) throw new Error('账号列表正在加载，请稍后重试');
  return window.AccountQuery.toLegacy(owner.getAccountSelectionSnapshot().query);
}
async function loadAccounts() {
  return window.AccountsPage?.refresh();
}
async function pollAccountPlanStatuses() {
  return window.AccountsPage?.pollStatuses();
}
function compactAccountStatus(text, fallback) {
  return Array.from(text).length > 10 ? fallback : text;
}

function accountCodexDisplay(r) {
  const status = String(r.codex_status || '').toLowerCase();
  // 旧记录可能把执行态直接存在 codex_status。
  const execution = String(r.codex_execution_status || status).toLowerCase();
  const active = ['queued', 'running', 'cancelling'].includes(execution);
  const reason = String(r.codex_error || (active ? '授权处理中' : ''));
  const display = (label, style, title = reason) => ({
    label, style, title, secondary: compactAccountStatus(reason, '执行异常'), secondaryTitle: reason,
  });
  if (accountIsDeactivated(r)) return display('封号', 'fail', '账号已确认停用/封禁');
  if (active) return display({queued: '排队中', running: '补跑中', cancelling: '停止中'}[execution], 'run');
  if (status === 'success' || status === 'completed') return display('已通过', 'ok');
  if (status === 'retrying') return display('补跑中', 'run');
  if (status === 'stopped') return display('已停止', 'mute');
  if (status === 'failed') return display('失败', 'fail');
  if (status === 'pending_confirmation' || r.codex_credential_state === 'pending_confirmation') return display('凭据核验缺失', 'mute');
  if (status === 'skipped') return display('已跳过', 'skip');
  return display('-', 'mute');
}

function accountHealthDisplay(r) {
  if (accountIsDeactivated(r)) {
    const reason = String(r.account_status_reason || '').trim();
    return {label: '已废号', style: 'fail', title: reason, secondary: compactAccountStatus(reason, '账号已停用'), secondaryTitle: reason};
  }
  const liveStatus = String(r.live_check_status || '').toLowerCase();
  if (liveStatus === 'failed') {
    const code = _liveCheckHttpStatus(r);
    const http = code ? `HTTP ${code}` : '';
    const reason = String(r.live_check_error || '').trim();
    const title = [http, reason].filter(Boolean).join('；');
    return {label: code === 401 || code === 403 ? 'Token 异常' : '查活失败', style: 'fail', title,
      secondary: http || compactAccountStatus(reason, '执行异常'), secondaryTitle: title};
  }
  if (liveStatus === 'queued' || liveStatus === 'running') {
    return {label: '查活中', style: 'mute'};
  }
  if (liveStatus === 'live') {
    const checkedAt = _fmtPlanTime(r.live_checked_at);
    return {label: '查活通过', style: 'ok', title: `上次查活通过：${checkedAt || '时间未记录'}；AT 有效期见 Token 列`,
      secondary: checkedAt ? checkedAt.replace(/^\d{4}-/, '') : '时间未记录', secondaryTitle: checkedAt};
  }
  return {label: '待查活', style: 'mute', title: '尚未完成查活，不能确认账号正常'};
}

function accountStatusLines(display, className) {
  const title = display.title ? ` title="${esc(display.title)}"` : '';
  const secondary = display.secondary ? `<div class="account-cell-line account-cell-line--sub" title="${esc(display.secondaryTitle || display.secondary)}">${esc(display.secondary)}</div>` : '';
  return `<div class="account-cell-lines"><div class="account-cell-line"><span class="${className} is-${display.style}"${title}>${esc(display.label)}</span></div>${secondary}</div>`;
}

function _codexCellV2(r) {
  if (accountIsDeactivated(r)) return '<span class="acc-v2-codex is-fail" title="账号已确认停用/封禁">封号</span>';
  const s = r.codex_status || '';
  const exec = r.codex_execution_status || '';
  const err = r.codex_error || '';
  const titleAttr = err ? ` title="${esc(err)}"` : '';
  if (['queued','running','cancelling'].includes(exec)) return `<span class="acc-v2-codex is-run"${titleAttr}>${exec === 'queued' ? '排队中' : exec === 'cancelling' ? '停止中' : '补跑中'}</span>`;
  if (s === 'success') return `<span class="acc-v2-codex is-ok"${titleAttr}>已通过</span>`;
  if (s === 'retrying') return `<span class="acc-v2-codex is-run"${titleAttr}>补跑中</span>`;
  if (s === 'stopped') return `<span class="acc-v2-codex is-mute"${titleAttr}>已停止</span>`;
  if (s === 'failed') return `<span class="acc-v2-codex is-fail"${titleAttr}>失败</span>`;
  if (s === 'pending_confirmation' || r.codex_credential_state === 'pending_confirmation') return `<span class="acc-v2-codex is-mute"${titleAttr}>凭据核验缺失</span>`;
  if (s === 'skipped') return `<span class="acc-v2-codex is-skip"${titleAttr}>已跳过</span>`;
  if (s === 'deactivated') return `<span class="acc-v2-codex is-fail" title="账号已被 OpenAI 删除/停用/封禁，无法授权">已废号</span>`;
  return `<span class="acc-v2-muted">-</span>`;
}
function _accountStatusCellV2(r) {
  const reason = String(r.account_status_reason || '').trim();
  const lines = (status, summary = '', summaryTitle = summary) => `<div class="account-cell-lines"><div class="account-cell-line">${status}</div>${summary ? `<div class="account-cell-line account-cell-line--sub" title="${esc(summaryTitle)}">${esc(short(summary, 34))}</div>` : ''}</div>`;
  if (accountIsDeactivated(r)) {
    return lines(`<span class="acc-v2-account-status is-fail"${reason ? ` title="${esc(reason)}"` : ''}>已废号</span>`, reason);
  }
  const liveStatus = String(r.live_check_status || '').toLowerCase();
  const liveHttp = _liveCheckHttpStatus(r);
  const liveReason = String(r.live_check_error || '').trim();
  if (liveStatus === 'failed') {
    const tokenIssue = liveHttp === 401 || liveHttp === 403;
    const label = tokenIssue ? `Token 异常 · HTTP ${liveHttp}` : '查活失败';
    const detail = [liveHttp ? `HTTP ${liveHttp}` : '', liveReason].filter(Boolean).join('；');
    return lines(`<span class="acc-v2-account-status is-fail"${detail ? ` title="${esc(detail)}"` : ''}>${label}</span>`, liveReason || (liveHttp ? `HTTP ${liveHttp}` : ''));
  }
  if (liveStatus === 'queued' || liveStatus === 'running') {
    return '<span class="acc-v2-account-status is-mute">查活中</span>';
  }
  if (liveStatus === 'live') {
    const checkedAt = _fmtPlanTime(r.live_checked_at);
    const title = `上次查活通过：${checkedAt || '时间未记录'}；AT 有效期见 Token 列`;
    const time = checkedAt ? checkedAt.replace(/^\d{4}-/, '') : '时间未记录';
    return lines(`<span class="acc-v2-account-status is-ok" title="${esc(title)}">查活通过</span>`, time, checkedAt || time);
  }
  return '<span class="acc-v2-account-status is-mute" title="尚未完成查活，不能确认账号正常">待查活</span>';
}
function _fmtPlanTime(v, dateOnly = false) {
  if (!v) return '';
  try {
    const d = new Date(v);
    if (Number.isNaN(d.getTime())) {
      const raw = String(v).replace('T', ' ').replace(/(\+00:00|Z)$/, '');
      return dateOnly ? raw.slice(0, 10) : raw;
    }
    const pad = n => String(n).padStart(2, '0');
    const day = `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
    return dateOnly ? day : `${day} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  } catch(e) {
    return String(v);
  }
}
function _billingLabel(v) {
  const x = (v || '').toString().toLowerCase();
  if (x === 'monthly') return '月付';
  if (x === 'yearly' || x === 'annual' || x === 'annually') return '年付';
  return v || '';
}
function _discountLabel(r) {
  const amount = r.discount_amount;
  const type = (r.discount_type || '').toString().toLowerCase();
  if (amount === undefined || amount === null || amount === '') return '';
  const n = Number(amount);
  if (type === 'percentage' && !Number.isNaN(n)) { const v = Number.isInteger(n) ? String(n) : String(n); return `${v}%折扣`; }
  if (!Number.isNaN(n)) return `${n}折扣`;
  return `${amount}折扣`;
}
