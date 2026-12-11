function _planCell(r) {
  const ok = r.plan_check_ok;
  const err = r.plan_check_error || '';
  const plan = String(r.current_plan_type || '').trim() || String(r.plan_type || '').trim() || '未查询';
  const checked = r.plan_checked_at ? `查询: ${r.plan_checked_at}` : '未查询实时套餐';
  const route = (r.plan_check_network_route || '').toString();
  const routeLabel = route === 'proxy' ? `网络: 代理${r.plan_check_proxy_used ? ` (${r.plan_check_proxy_used})` : ''}` :
    route === 'direct_fallback' ? `网络: 直连回退${r.plan_check_proxy_fallback_reason ? ` (${r.plan_check_proxy_fallback_reason})` : ''}` :
    route === 'direct' ? '网络: 直连' : '';
  const registrationRoute = r.registration_proxy_region
    ? `注册出口: ${r.registration_proxy_provider || '代理'} / ${r.registration_proxy_region}` : '';
  const title = [err || checked, registrationRoute, routeLabel].filter(Boolean).join('；');
  const lower = plan.toLowerCase();

  if (lower === 'free') {
    const text = plan;
    const cls = 'status-success';
    return `<span class="pill ${cls}" data-accounts-tooltip="${esc(title)}" tabindex="0">${esc(text)}</span>`;
  }

  const cls = lower === '未查询' ? 'status-used' : 'status-success';
  const expireRaw = r.plan_expires_at || r.expires_at || r.plan_renews_at || r.renews_at || '';
  const expire = _fmtPlanTime(expireRaw, true);
  const billing = _billingLabel(r.billing_period);
  const discount = _discountLabel(r);
  const text = plan;
  const detail = [title];
  if (billing) detail.push(`计费周期: ${billing}`);
  if (r.billing_currency) detail.push(`币种: ${r.billing_currency}`);
  if (expireRaw) detail.push(`到期时间: ${expire || expireRaw}`);
  if (r.plan_renews_at) detail.push(`续费时间: ${r.plan_renews_at}`);
  if (discount) detail.push(`折扣: ${discount}`);
  if (r.discount_expires_at) detail.push(`折扣结束: ${r.discount_expires_at}`);
  if (r.discount_promo_campaign_id) detail.push(`优惠: ${r.discount_promo_campaign_id}`);
  return `<span class="pill ${cls}" data-accounts-tooltip="${esc(detail.join('；'))}" tabindex="0">${esc(text)}</span>`;
}
function _quotaWindowLabel(w) {
  const labels = {five_hour: '5H', weekly: 'WEEKLY', monthly: 'MONTH', daily: 'DAY', custom: 'CUSTOM'};
  const kind = String(w?.kind || '').toLowerCase();
  return labels[kind] || String(w?.label || 'OTHER').trim().toUpperCase();
}
function _quotaPercent(v) {
  const n = Number(v);
  if (!Number.isFinite(n)) return '';
  return `${Math.round(Math.max(0, Math.min(100, n)))}%`;
}
function _quotaWindowDetail(w) {
  const parts = [_quotaWindowLabel(w)];
  const used = _quotaPercent(w.used_percent);
  const remaining = _quotaPercent(w.remaining_percent);
  if (used) parts.push(`已用 ${used}`);
  if (remaining) parts.push(`剩余 ${remaining}`);
  const resetAt = Number(w.reset_at);
  if (Number.isFinite(resetAt) && resetAt > 0) {
    const date = new Date((resetAt > 1e12 ? resetAt / 1000 : resetAt) * 1000);
    if (!Number.isNaN(date.getTime())) parts.push(`重置于 ${date.toLocaleString()}`);
  }
  return parts.join(' · ');
}
function _quotaCell(r) {
  const windows = Array.isArray(r.quota_windows) ? r.quota_windows.filter(Boolean) : [];
  const status = String(r.quota_status || '').toLowerCase();
  const checked = r.quota_checked_at || r.quota_last_success_at || '';
  const error = r.quota_error || '';
  if (!windows.length) {
    if (status === 'queued' || status === 'running' || ['queued', 'running'].includes(String(r.plan_check_status || '').toLowerCase())) {
      return '<span class="pill status-running">查询中</span>';
    }
    if (status === 'failed') {
      return `<span class="pill status-failed" data-accounts-tooltip="${esc(error || '额度查询失败')}" tabindex="0">查询失败</span>`;
    }
    if (status === 'success') {
      return `<span class="acc-v2-muted" data-accounts-tooltip="${esc(checked ? `查询于 ${checked}` : '额度接口未返回窗口')}" tabindex="0">未返回窗口</span>`;
    }
    return '<span class="acc-v2-muted" data-accounts-tooltip="尚未查询额度" tabindex="0">未查询</span>';
  }
  const details = windows.map(_quotaWindowDetail);
  if (status === 'failed') details.push(`本次查询失败: ${error || '未知错误'}；显示上次成功快照`);
  if (checked) details.push(`查询于 ${checked}`);
  const priority = {five_hour: 0, weekly: 1};
  const visible = windows.map((window, index) => ({window, index})).sort((left, right) =>
    (priority[String(left.window.kind || '').toLowerCase()] ?? 2) - (priority[String(right.window.kind || '').toLowerCase()] ?? 2) || left.index - right.index,
  ).slice(0, 2);
  const singleLineClass = visible.length === 1 ? ' quota-cell--single' : '';
  return `<div class="quota-cell${singleLineClass}" data-accounts-tooltip="${esc(details.join('；'))}" tabindex="0">${visible.map(({window}) => `<div class="quota-cell-line">${esc(_quotaWindowLabel(window))}</div>`).join('')}</div>`;
}
