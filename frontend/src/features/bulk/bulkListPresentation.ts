import type { BulkNavigation, BulkRecord } from './contracts';

export const operations: Record<string, string> = {
  plan_check: '查询套餐',
  token_refresh: '刷新 AT',
  password_setup: '补密码',
  twofa_setup: '补 2FA',
  codex_retry: '补 Codex',
  account_completion: '组合补全',
};
export const stateTone = (state: string) =>
  state === 'active' || state === 'settling'
    ? 'active'
    : ['paused', 'cancel_requested', 'stop_requested'].includes(state)
      ? 'warning'
      : 'neutral';
export const states: Record<string, string> = {
  active: '执行中',
  paused: '已暂停',
  cancel_requested: '取消中',
  stop_requested: '停止中',
  ended: '已结束',
};
const statusLabels: Record<string, string> = {
  ...states,
  settling: '汇总中',
  completed: '已完成',
  preparing: '准备中',
};
const terminal = ['success', 'partial_success', 'failed', 'not_executed', 'cancelled'];
const failedAliases = ['attention_required', 'request_unknown', 'manual_reconcile', 'unknown', 'unconfirmed'];
function object(value: unknown): BulkRecord {
  return value && typeof value === 'object' && !Array.isArray(value) ? (value as BulkRecord) : {};
}
function count(value: unknown): number | null {
  return typeof value === 'number' && Number.isFinite(value) && value >= 0 ? value : null;
}
function text(value: unknown, fallback = '—'): string {
  return value == null || value === '' ? fallback : String(value);
}
export function bulkListRows(
  items: readonly (BulkRecord & { id: string })[],
  formatDateTime: (value: unknown) => string,
) {
  return items.map((item) => {
    const rawCounts = object(item.summary ?? item.counts),
      counts: Record<string, number> = {};
    for (const [key, value] of Object.entries(rawCounts))
      if (count(value) !== null) counts[key] = value as number;
    const total = count(item.target_count);
    const known = total === 0 || Object.keys(counts).length > 0;
    for (const alias of failedAliases) {
      if (alias in counts) {
        counts.failed = (counts.failed || 0) + counts[alias]!;
        delete counts[alias];
      }
    }
    const control = object(item.control),
      operation = object(item.operation);
    const paused = Boolean(control.paused ?? item.is_paused);
    const state = paused ? 'paused' : text(control.state ?? item.control_state ?? item.state, 'preparing');
    const key = text(operation.key ?? item.operation_key ?? item.action_key);
    const id = item.id;
    const done = known ? terminal.reduce((sum, value) => sum + (counts[value] || 0), 0) : null;
    const percent =
      total === null || done === null
        ? null
        : total === 0
          ? 0
          : Math.min(100, Math.round((100 * done) / total));
    const segments =
      total && known
        ? [
            { key: 'success', value: counts.success || 0 },
            { key: 'partial', value: counts.partial_success || 0 },
            { key: 'failed', value: counts.failed || 0 },
            { key: 'other', value: (counts.not_executed || 0) + (counts.cancelled || 0) },
          ]
            .filter((seg) => seg.value > 0)
            .map((seg) => ({ key: seg.key, width: `${(100 * seg.value) / total}%` }))
        : [];
    return {
      id,
      name: text(item.name ?? item.title, `批次 #${id}`),
      operation: operations[key] || key,
      state,
      status: statusLabels[state] || state,
      counts,
      partialCount: counts.partial_success || 0,
      known,
      done,
      total,
      percent,
      segments,
      createdAt: formatDateTime(item.created_at),
    };
  });
}
export type BulkListRow = ReturnType<typeof bulkListRows>[number];

function resultSummary(summary: BulkRecord) {
  const success = count(summary.success_targets);
  const partial = count(summary.partial_success_targets);
  let failed = count(summary.failed_targets);
  const oldFailed = count(summary.attention_targets);
  if (oldFailed !== null && failed !== null) failed += oldFailed;
  const total = success !== null && partial !== null && failed !== null ? success + partial + failed : null;
  return { success, partial, failed, total };
}
function percentage(value: number, total: number): string {
  return ((100 * value) / total).toFixed(1);
}
export function bulkListKpis(summary: BulkRecord, filtered: boolean) {
  const total = count(summary.total_batches);
  const paused = count(summary.paused_batches);
  const ended = count(summary.ended_batches);
  const result = resultSummary(summary);
  return [
    {
      key: 'total_batches',
      label: '批次总数',
      value: total,
      unit: '批',
      tone: 'neutral',
      detail: filtered ? '当前筛选' : '全部批次',
      filterState: '' as const,
    },
    {
      key: 'active_batches',
      label: '执行中',
      value: count(summary.active_batches),
      unit: '批',
      tone: 'active',
      detail: paused === null ? '' : `已暂停 ${paused.toLocaleString('zh-CN')}`,
      filterState: 'active' as const,
    },
    {
      key: 'ended_batches',
      label: '已结束',
      value: ended,
      unit: '批',
      tone: 'neutral',
      detail: ended !== null && total ? `占 ${percentage(ended, total)}%` : '',
      filterState: 'ended' as const,
    },
    {
      key: 'success_targets',
      label: '成功账号',
      value: result.success,
      unit: '个',
      tone: 'success',
      detail: result.partial === null ? '' : `部分成功 ${result.partial.toLocaleString('zh-CN')}`,
    },
    {
      key: 'failed_targets',
      label: '失败账号',
      value: result.failed,
      unit: '个',
      tone: 'warning',
      detail: result.failed !== null && result.total ? `占 ${percentage(result.failed, result.total)}%` : '',
    },
    {
      key: 'success_rate',
      label: '成功率',
      value: result.total && result.success !== null ? (100 * result.success) / result.total : null,
      unit: '%',
      tone: 'success',
      detail: '',
      available: result.total !== null,
    },
  ]
    .filter((item) => item.value !== null || item.available)
    .map((item) => ({
      ...item,
      display:
        item.value === null
          ? '—'
          : item.key === 'success_rate'
            ? item.value.toFixed(1)
            : item.value.toLocaleString('zh-CN'),
    }));
}
export function bulkListResultSegments(summary: BulkRecord) {
  const { success, partial, failed, total } = resultSummary(summary);
  if (!total) return [];
  return [
    { key: 'success', label: '成功', value: success! },
    { key: 'partial', label: '部分成功', value: partial! },
    { key: 'failed', label: '失败', value: failed! },
  ].map((item) => ({ ...item, width: `${(100 * item.value) / total}%` }));
}
export function bulkListFilterChips(nav: BulkNavigation) {
  const values = [
    ['q', nav.q ? `批次：${nav.q}` : ''],
    ['operation', nav.operation ? `操作：${operations[nav.operation] || nav.operation}` : ''],
    ['state', nav.state ? `状态：${states[nav.state] || nav.state}` : ''],
    [
      'date',
      nav.created_from || nav.created_to
        ? `创建日期：${nav.created_from || '不限'} 至 ${nav.created_to || '不限'}`
        : '',
    ],
  ];
  return values
    .filter(([, value]) => value)
    .map(([key, label]) => ({ key: key!, label: label!, removeLabel: `移除${label}` }));
}
