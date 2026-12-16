import metadata from '../../generated/account-filter-metadata.json';

export type AccountRecord = Readonly<Record<string, unknown>>;

export interface AccountConfigField {
  key?: unknown;
  value?: unknown;
}

export interface AccountAtRefreshSettings {
  driver: 'browser_roxy' | 'protocol';
  debugEnabled: boolean;
  label: string;
  description: string;
  debugDescription: string;
  title: string;
}

const DEFAULT_BATCH_WORKERS = 3;

const FACET_LABELS: Readonly<Record<string, Readonly<Record<string, string>>>> = {
  ...Object.fromEntries(Object.values(metadata.fields).map((field) => [field.group, field.labels])),
  status: {
    queued: '排队中',
    pending: '排队中',
    running: '运行中',
    waiting: '等待中',
    stopping: '停止中',
    cancelling: '停止中',
    settling: '收尾中',
    failed: '失败',
    partial_success: '部分成功',
    password_confirmation_pending: '失败',
    success: '成功',
    stopped: '已停止',
    cancelled: '已取消',
    interrupted: '执行中断',
    deactivated: '已停用',
    unsupported: '不支持',
    attention_required: '失败',
    request_unknown: '失败',
    manual_reconcile: '失败',
    available: '可用',
    used: '已使用',
    pending_sync: '导入处理中',
    tombstone: '本地已删除',
    replaced: '换绑后邮箱',
    disabled: '停用',
    exported: '已导出',
    unexported: '未导出',
    archived: '已归档',
  },
  token: { has: '有 Token', none: '无 Token' },
  run_count: { '0': '0 次', '1': '1 次', '2': '2 次', '3': '3 次', '4+': '4 次及以上' },
};

export function asAccountRecord(row: object): AccountRecord {
  return row as AccountRecord;
}

export function accountIsDeactivated(row: object): boolean {
  const r = asAccountRecord(row);
  return ['account_status', 'codex_status', 'codex_credential_state'].some(
    (key) => String(r[key] ?? '').toLowerCase() === 'deactivated',
  );
}

export function accountFacetLabel(group: string, value: unknown): string {
  const key = String(value ?? '').toLowerCase();
  if (group === 'plan') {
    return key === 'unqueried' ? '未查询' : key ? key.charAt(0).toUpperCase() + key.slice(1) : '-';
  }
  if (group === 'quota' && key.includes('+')) {
    const quotaMap = FACET_LABELS.quota ?? {};
    return key
      .split('+')
      .map((kind) => (Object.hasOwn(quotaMap, kind) ? quotaMap[kind]! : kind))
      .join(' + ');
  }
  const map = Object.hasOwn(FACET_LABELS, group) ? FACET_LABELS[group] : undefined;
  return (map && Object.hasOwn(map, key) ? map[key] : undefined) || key || '-';
}

export function accountRegistrationDriverLabel(value: unknown): string {
  const key = String(value ?? '')
    .trim()
    .toLowerCase();
  const labels = metadata.fields.registration_driver.labels as Readonly<Record<string, string>>;
  return Object.hasOwn(labels, key) ? labels[key]! : labels.unknown!;
}

export function formatAccountDateTime(value: unknown): string {
  if (value == null || value === '') return '-';
  const date = value instanceof Date ? value : new Date(String(value));
  if (Number.isNaN(date.getTime())) {
    const raw = String(value).trim();
    return raw ? `无效时间：${raw}` : '时间缺失';
  }
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`;
}

export function formatPlanTime(value: unknown, dateOnly = false): string {
  if (!value) return '';
  try {
    const date = value instanceof Date ? value : new Date(String(value));
    if (Number.isNaN(date.getTime())) {
      const raw = String(value)
        .replace('T', ' ')
        .replace(/(\+00:00|Z)$/, '');
      return dateOnly ? raw.slice(0, 10) : raw;
    }
    const pad = (n: number) => String(n).padStart(2, '0');
    const day = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
    return dateOnly ? day : `${day} ${pad(date.getHours())}:${pad(date.getMinutes())}`;
  } catch {
    return String(value);
  }
}

export function billingLabel(value: unknown): string {
  const key = String(value ?? '').toLowerCase();
  if (key === 'monthly') return '月付';
  if (key === 'yearly' || key === 'annual' || key === 'annually') return '年付';
  return String(value ?? '');
}

export function discountLabel(row: object): string {
  const r = asAccountRecord(row);
  const amount = r.discount_amount;
  const type = String(r.discount_type ?? '').toLowerCase();
  if (amount === undefined || amount === null || amount === '') return '';
  const num = Number(amount);
  if (type === 'percentage' && !Number.isNaN(num)) {
    return `${String(num)}折扣`.replace(/^(\d+(?:\.\d+)?)折扣$/, '$1%折扣');
  }
  if (!Number.isNaN(num)) return `${num}折扣`;
  return `${String(amount)}折扣`;
}

export function getAccountOperationWorkers(
  fields: readonly AccountConfigField[] = [],
  fallback = DEFAULT_BATCH_WORKERS,
): number {
  const configured = fields.find((item) => item?.key === 'ACCOUNT_BATCH_WORKERS');
  return Math.max(1, Number(configured?.value ?? fallback) || DEFAULT_BATCH_WORKERS);
}

export function configuredLiveCheckDriver(fields: readonly AccountConfigField[] = []): string | null {
  const configured = fields.find((item) => item?.key === 'ACCOUNT_LIVE_CHECK_DRIVER');
  const value = String(configured?.value ?? '')
    .trim()
    .toLowerCase();
  return value || null;
}

export function accountAtRefreshUiSettings(
  fields: readonly AccountConfigField[] = [],
): AccountAtRefreshSettings {
  const items = Array.isArray(fields) ? fields : [];
  const driverField = items.find((item) => item?.key === 'ACCOUNT_AT_REFRESH_DRIVER');
  const driver: 'browser_roxy' | 'protocol' =
    String(driverField?.value ?? 'protocol')
      .trim()
      .toLowerCase() === 'browser_roxy'
      ? 'browser_roxy'
      : 'protocol';
  const debugValue = items.find((item) => item?.key === 'ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED')?.value;
  const debugEnabled =
    debugValue === true ||
    String(debugValue ?? '')
      .trim()
      .toLowerCase() === 'true';
  const requestedVersion = String(
    items.find((item) => item?.key === 'OPENAI_PROTOCOL_VERSION')?.value ?? 'v1',
  )
    .trim()
    .toLowerCase();
  const version = ['v2', 'v3'].includes(requestedVersion) ? requestedVersion : 'v1';
  const label = driverField
    ? driver === 'browser_roxy'
      ? 'Roxy 指纹浏览器'
      : `协议刷新（${version}）`
    : '已保存的刷新驱动';
  const description =
    driver === 'protocol' && version === 'v3'
      ? `使用${label}先复用该账号有效的登录会话；会话失效或尚未保存时，按实际挑战完成密码、2FA 或邮箱验证，核对账号身份并保存最新 accessToken。`
      : `使用${label}重新登录，按实际挑战完成密码、2FA 或邮箱验证，并保存最新 accessToken。`;
  const debugDescription = debugEnabled
    ? 'Roxy 刷新调试已开启：实际使用 Roxy 时将显示浏览器并全程抓包；失败保留窗口，可从任务日志查看现场并下载 HAR。'
    : '';
  return {
    driver,
    debugEnabled,
    label,
    description,
    debugDescription,
    title: description + (debugEnabled ? ' Roxy 调试已开启，失败保留窗口。' : ''),
  };
}
