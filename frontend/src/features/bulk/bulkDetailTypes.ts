import type { BulkRecord } from './contracts';

export interface BulkConfirmation {
  title: string;
  description: string;
  label: string;
  count: number;
  scopeLabel: string;
  path: string;
  intentScope: string;
  body: BulkRecord;
  navigationKey: string;
  kind: 'retry' | 'control';
}

export const retryStates = ['failed', 'partial_success', 'not_executed', 'cancelled'];

export const bulkTargetFilters = [
  'running',
  'queued',
  'success',
  'failed',
  'partial_success',
  'pending_submit',
  'waiting_account',
  'waiting',
  'not_executed',
  'cancelled',
];

export const bulkRetryOptions = [
  ['failed', '失败'],
  ['partial_success', '部分成功'],
  ['not_executed', '未执行'],
  ['cancelled', '已取消'],
  ['unsuccessful', '全部未成功'],
] as const;

export function buildDetailFilterChips(
  resultState: string | undefined,
  targetQuery: string,
  formatState: (value: unknown) => string,
) {
  const chips: { key: string; label: string; title: string; removeLabel: string }[] = [];
  if (resultState) {
    const text = `结果状态：${formatState(resultState)}`;
    chips.push({ key: 'result_state', label: text, title: text, removeLabel: '清除结果状态筛选' });
  }
  if (targetQuery) {
    const text = `搜索：${targetQuery}`;
    chips.push({ key: 'q', label: text, title: text, removeLabel: '清除账号搜索' });
  }
  return chips;
}

export function focusIfVisible(trigger: HTMLElement | null) {
  if (!trigger?.isConnected || trigger.hasAttribute('disabled') || trigger.closest('[hidden],[inert]'))
    return;
  let node: HTMLElement | null = trigger;
  while (node) {
    if (getComputedStyle(node).display === 'none' || getComputedStyle(node).visibility === 'hidden') return;
    node = node.parentElement;
  }
  trigger.focus({ preventScroll: true });
}

export function errorMessage(cause: unknown) {
  return cause instanceof Error ? cause.message : String(cause);
}
