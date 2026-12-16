import type { TaskId } from '../../api/taskIds';
import { accountRefreshPresentation } from './accountRefreshPresentation';
import { frozenCopy, ownProperty } from './accountActionShared';
import type { AccountTaskOpen } from './taskNavigation';
import type { AccountActionContext } from './useAccounts';

export interface AccountQueuedDependencies {
  refresh(context: AccountActionContext): Promise<unknown>;
  pollStatuses(context: AccountActionContext): Promise<boolean>;
  refreshSummary(): void | Promise<unknown>;
  operationWorkers(): number;
  configuredLiveCheckDriver(): string | null;
  /** Inject the shared GET /api/config cache with its existing 30,000 ms TTL. */
  readConfig(): Promise<unknown>;
  fallbackConfig(): unknown;
  openLiveLog(email: string): void | Promise<unknown>;
  openAccountTaskLog(taskId: TaskId, runId: TaskId | null): void | Promise<unknown>;
  openTasks(options: AccountTaskOpen): void | Promise<unknown>;
  openReceiptTask?(taskId: TaskId, runId: TaskId | null): void | Promise<unknown>;
  isOwnerActive(): boolean;
  updateBusyLabel?(descriptor: string, trigger: HTMLElement | null, label: string): void;
}

export type QueuedActionKind = 'plan' | 'live' | 'token';

export interface QueuedActionSpec {
  kind: QueuedActionKind;
  single: boolean;
  error: string;
}

export const queuedActions: Readonly<Record<string, QueuedActionSpec>> = {
  'plan-check': { kind: 'plan', single: true, error: '' },
  checkSelectedPlans: { kind: 'plan', single: false, error: '批量查询失败: ' },
  'account-live-check': { kind: 'live', single: true, error: '查活失败: ' },
  checkSelectedLive: { kind: 'live', single: false, error: '查活失败: ' },
  'account-refresh-token': { kind: 'token', single: true, error: '刷新AT失败: ' },
  refreshSelectedToken: { kind: 'token', single: false, error: '刷新AT失败: ' },
};

export const queuedOperationTypes: Readonly<Record<QueuedActionKind, string>> = {
  plan: 'plan_check',
  live: 'live_check',
  token: 'token_refresh',
};

export const queuedReceiptLabels = {
  plan: '查套餐',
  live: '查活',
  token: '刷新 AT',
};

export const isQueuedActionSupported = (name: string) => ownProperty(queuedActions, name);

export function queuedResponseRows(value: unknown): Record<string, unknown>[] {
  if (value == null) return [];
  if (!Array.isArray(value)) throw new Error('服务端响应格式无效');
  return value.map((item) => {
    if (!item || typeof item !== 'object' || Array.isArray(item)) throw new Error('服务端响应格式无效');
    return item as Record<string, unknown>;
  });
}

export function queuedResponseCount(value: unknown): number {
  const result = Number(value || 0);
  if (!Number.isSafeInteger(result) || result < 0) throw new Error('服务端响应格式无效');
  return result;
}

export function contextForQueuedReads(context: AccountActionContext, ids: number[]): AccountActionContext {
  // List callbacks need the captured scope; they never need credential or display data.
  return frozenCopy({
    accountIds: ids.map(String),
    expectedEmails: { ...context.expectedEmails },
    querySnapshot: context.querySnapshot,
    archived: context.archived,
    rowHints: [],
  });
}

export function queuedQueueReasons(result: Record<string, unknown>): string {
  const reasons = [...queuedResponseRows(result.skipped), ...queuedResponseRows(result.failed)]
    .map((item) =>
      String(item.reason || item.error || '')
        .replace(/\s+/g, ' ')
        .trim(),
    )
    .filter(Boolean);
  if (!reasons.length) return '';
  const details = reasons
    .slice(0, 3)
    .map((reason) => (reason.length > 80 ? `${reason.slice(0, 80)}…` : reason));
  return `；${details.join('；')}${reasons.length > 3 ? `；另有 ${reasons.length - 3} 条原因` : ''}`;
}

export function queuedTargetFor(context: AccountActionContext, id: number): string {
  const row = context.rowHints.find((item) => String(item.id) === String(id));
  const target = String(row?.email || context.expectedEmails[String(id)] || '').trim();
  return target || String(id);
}

function listLength(value: unknown): number {
  return Array.isArray(value) ? value.length : 0;
}

export function hasAcceptedQueuedTask(result: Record<string, unknown>, single: boolean): boolean {
  const queued = listLength(result.started) + listLength(result.queued) + listLength(result.reused);
  const counted =
    queuedResponseCount(result.started_count) +
    queuedResponseCount(result.queued_count) +
    queuedResponseCount(result.reused_count);
  if (queued > 0 || counted > 0) return true;
  return single && (result.accepted === true || result.started === true);
}

export function tokenRefreshSettings(raw: unknown): { description: string; debugDescription: string } {
  const fields = Array.isArray(raw)
    ? (raw.filter((item) => item && typeof item === 'object') as Record<string, unknown>[])
    : [];
  const { description, debugDescription } = accountRefreshPresentation(fields);
  return { description, debugDescription };
}
