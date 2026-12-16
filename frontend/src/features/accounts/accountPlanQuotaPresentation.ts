import {
  asAccountRecord,
  billingLabel,
  discountLabel,
  formatPlanTime,
  type AccountRecord,
} from './accountFilterLabels';

export interface PlanCellModel {
  kind: 'plan';
  text: string;
  pillClass: 'status-success' | 'status-used';
  tooltip: string;
}

export interface QuotaCellModel {
  kind: 'quota';
  state: 'running' | 'failed' | 'empty_success' | 'unqueried' | 'windows';
  label: string;
  tooltip: string;
  lines: string[];
  singleLine: boolean;
}

export function buildPlanCellModel(row: object): PlanCellModel {
  const r = asAccountRecord(row);
  const err = String(r.plan_check_error ?? '');
  const plan = String(r.current_plan_type ?? '').trim() || String(r.plan_type ?? '').trim() || '未查询';
  const checked = r.plan_checked_at ? `查询: ${String(r.plan_checked_at)}` : '未查询实时套餐';
  const route = String(r.plan_check_network_route ?? '');
  const routeLabel =
    route === 'proxy'
      ? `网络: 代理${r.plan_check_proxy_used ? ` (${String(r.plan_check_proxy_used)})` : ''}`
      : route === 'direct_fallback'
        ? `网络: 直连回退${r.plan_check_proxy_fallback_reason ? ` (${String(r.plan_check_proxy_fallback_reason)})` : ''}`
        : route === 'direct'
          ? '网络: 直连'
          : '';
  const registrationRoute = r.registration_proxy_region
    ? `注册出口: ${String(r.registration_proxy_provider ?? '代理')} / ${String(r.registration_proxy_region)}`
    : '';
  const title = [err || checked, registrationRoute, routeLabel].filter(Boolean).join('；');
  const lower = plan.toLowerCase();

  if (lower === 'free') {
    return { kind: 'plan', text: plan, pillClass: 'status-success', tooltip: title };
  }
  const pillClass = lower === '未查询' ? 'status-used' : 'status-success';
  const expireRaw = r.plan_expires_at || r.expires_at || r.plan_renews_at || r.renews_at || '';
  const expire = formatPlanTime(expireRaw, true);
  const billing = billingLabel(r.billing_period);
  const discount = discountLabel(r);
  const detail = [title];
  if (billing) detail.push(`计费周期: ${billing}`);
  if (r.billing_currency) detail.push(`币种: ${String(r.billing_currency)}`);
  if (expireRaw) detail.push(`到期时间: ${expire || String(expireRaw)}`);
  if (r.plan_renews_at) detail.push(`续费时间: ${String(r.plan_renews_at)}`);
  if (discount) detail.push(`折扣: ${discount}`);
  if (r.discount_expires_at) detail.push(`折扣结束: ${String(r.discount_expires_at)}`);
  if (r.discount_promo_campaign_id) detail.push(`优惠: ${String(r.discount_promo_campaign_id)}`);
  return { kind: 'plan', text: plan, pillClass, tooltip: detail.join('；') };
}

function quotaWindowLabel(window: AccountRecord): string {
  const labels: Record<string, string> = {
    five_hour: '5H',
    weekly: 'WEEKLY',
    monthly: 'MONTH',
    daily: 'DAY',
    custom: 'CUSTOM',
  };
  const kind = String(window?.kind ?? '').toLowerCase();
  return (
    labels[kind] ||
    String(window?.label ?? 'OTHER')
      .trim()
      .toUpperCase()
  );
}

function quotaPercent(value: unknown): string {
  const num = Number(value);
  if (!Number.isFinite(num)) return '';
  return `${Math.round(Math.max(0, Math.min(100, num)))}%`;
}

function quotaWindowDetail(window: AccountRecord): string {
  const parts = [quotaWindowLabel(window)];
  const used = quotaPercent(window.used_percent);
  const remaining = quotaPercent(window.remaining_percent);
  if (used) parts.push(`已用 ${used}`);
  if (remaining) parts.push(`剩余 ${remaining}`);
  const resetAt = Number(window.reset_at);
  if (Number.isFinite(resetAt) && resetAt > 0) {
    const date = new Date((resetAt > 1e12 ? resetAt / 1000 : resetAt) * 1000);
    if (!Number.isNaN(date.getTime())) parts.push(`重置于 ${date.toLocaleString()}`);
  }
  return parts.join(' · ');
}

export function buildQuotaCellModel(row: object): QuotaCellModel {
  const r = asAccountRecord(row);
  const windows = Array.isArray(r.quota_windows) ? (r.quota_windows as AccountRecord[]).filter(Boolean) : [];
  const status = String(r.quota_status ?? '').toLowerCase();
  const checked = String(r.quota_checked_at ?? r.quota_last_success_at ?? '');
  const error = String(r.quota_error ?? '');

  if (!windows.length) {
    if (
      status === 'queued' ||
      status === 'running' ||
      ['queued', 'running'].includes(String(r.plan_check_status ?? '').toLowerCase())
    ) {
      return { kind: 'quota', state: 'running', label: '查询中', tooltip: '', lines: [], singleLine: false };
    }
    if (status === 'failed') {
      return {
        kind: 'quota',
        state: 'failed',
        label: '查询失败',
        tooltip: error || '额度查询失败',
        lines: [],
        singleLine: false,
      };
    }
    if (status === 'success') {
      return {
        kind: 'quota',
        state: 'empty_success',
        label: '未返回窗口',
        tooltip: checked ? `查询于 ${checked}` : '额度接口未返回窗口',
        lines: [],
        singleLine: false,
      };
    }
    return {
      kind: 'quota',
      state: 'unqueried',
      label: '未查询',
      tooltip: '尚未查询额度',
      lines: [],
      singleLine: false,
    };
  }
  const details = windows.map(quotaWindowDetail);
  if (status === 'failed') details.push(`本次查询失败: ${error || '未知错误'}；显示上次成功快照`);
  if (checked) details.push(`查询于 ${checked}`);
  const priority: Record<string, number> = { five_hour: 0, weekly: 1 };
  const visible = windows
    .map((window, index) => ({ window, index }))
    .sort(
      (left, right) =>
        (priority[String(left.window.kind ?? '').toLowerCase()] ?? 2) -
          (priority[String(right.window.kind ?? '').toLowerCase()] ?? 2) || left.index - right.index,
    )
    .slice(0, 2);
  return {
    kind: 'quota',
    state: 'windows',
    label: '',
    tooltip: details.join('；'),
    lines: visible.map(({ window }) => quotaWindowLabel(window)),
    singleLine: visible.length === 1,
  };
}
