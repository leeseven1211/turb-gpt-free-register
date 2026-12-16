import type { RegistrationBatch, RegistrationMeta, RegistrationSummary } from '../../api/registration';

export type StatusTone = 'success' | 'danger' | 'warning' | 'active' | 'neutral';

export function computeActiveJobCount(
  statusCounts: Record<string, number>,
  batch: RegistrationBatch | null,
): number {
  if (statusCounts.active !== undefined) return statusCounts.active;
  const counts = Object.keys(statusCounts).length ? statusCounts : batch?.status_counts || {};
  return ['pending', 'running', 'stopping'].reduce((total, key) => total + Number(counts[key] || 0), 0);
}

export function supplyValue(supply: Record<string, unknown>, key: string): number | string {
  const value = supply[key];
  return Number.isInteger(value) && Number(value) >= 0
    ? Number(value)
    : supply.status === 'error'
      ? '读取失败'
      : '未知';
}

export function formatSupplyHint(supply: Record<string, unknown>): string {
  return `仅统计本地库存；用完后请手动导入；邮箱由 Email Butler 等邮箱服务准备${supply.reason ? `；${supply.reason}` : ''}`;
}

export function buildInventoryMetrics(summary: RegistrationSummary | null, supply: Record<string, unknown>) {
  return [
    { label: '已注册', value: summary?.accounts ?? '—' },
    { label: '本地邮箱总数', value: supplyValue(supply, 'total') },
    { label: '本地可用', value: supplyValue(supply, 'available') },
    { label: '本地已用', value: supplyValue(supply, 'used') },
    { label: '本地失败', value: supplyValue(supply, 'failed') },
  ];
}

const DRIVER_LABELS: Record<string, string> = {
  protocol: '本地优化 Protocol（历史）',
  protocol_oss: '开源 Protocol（历史）',
  protocol_oss_2: '开源protocol-2',
  sentinel_rs: 'Rust sentinel-rs',
  roxy: '本地 Roxy',
  roxy_oss: '开源 Roxy（历史）',
};

export function formatDriverLabel(meta: RegistrationMeta | null, value: unknown): string {
  return (
    meta?.registration_drivers?.find((item) => String(item.value) === String(value))?.label ||
    DRIVER_LABELS[String(value || '')] ||
    String(value || '未知')
  );
}

const STATUS_LABELS: Record<string, string> = {
  pending: '排队中',
  queued: '排队中',
  waiting: '等待中',
  running: '运行中',
  stopping: '停止中',
  success: '成功',
  failed: '失败',
  partial_success: '部分成功',
  cancelled: '已取消',
  stopped: '已停止',
  interrupted: '执行中断',
  request_unknown: '失败',
  manual_reconcile: '失败',
  attention_required: '失败',
  unsupported: '不支持',
  deactivated: '已停用',
  debug_paused: '调试暂停',
  password_confirmation_pending: '失败·密码响应缺失',
};

export function formatStatusLabel(value: unknown): string {
  return STATUS_LABELS[String(value)] || String(value || '等待中');
}

const DANGER_STATUSES = [
  'failed',
  'interrupted',
  'request_unknown',
  'manual_reconcile',
  'attention_required',
  'unsupported',
  'deactivated',
  'password_confirmation_pending',
];

export function formatStatusTone(job: unknown): StatusTone {
  const row =
    job && typeof job === 'object'
      ? (job as { debug_state?: unknown; display_status?: unknown; status?: unknown })
      : null;
  const raw = String(
    row?.debug_state === 'paused' ? 'debug_paused' : row?.display_status || row?.status || '',
  );
  if (raw === 'success') return 'success';
  if (['partial_success', 'debug_paused', 'stopping'].includes(raw)) return 'warning';
  if (['running', 'pending', 'queued', 'waiting'].includes(raw)) return 'active';
  if (DANGER_STATUSES.includes(raw)) return 'danger';
  return 'neutral';
}
