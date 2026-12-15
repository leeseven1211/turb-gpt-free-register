import type { TaskId } from '../../api/taskIds';
import { accountBulkUnqueuedReasons } from './useC2aReimport';
import type { AccountTaskOpen } from './taskNavigation';
import type { AccountActionContext } from './useAccounts';
import { frozenCopy, ownProperty } from './accountActionShared';

export interface EmailChangeSource {
  value: string;
  label: string;
  enabled: boolean;
  reason: string;
}
export interface EmailChangeAccount {
  id: number;
  email: string;
  email_source: string;
}
export interface AccountEmailChangeDependencies {
  request(path: string, options?: RequestInit): Promise<unknown>;
  notify(message: string): void;
  refreshAccounts(context: AccountActionContext): void | Promise<unknown>;
  openTasks(options: AccountTaskOpen): void | Promise<unknown>;
  openTask?(id: TaskId, runId: TaskId | null): void | Promise<unknown>;
  syncModalScrollLock(): void;
  fallbackFocus?(): HTMLElement | null;
}
export interface EmailChangeLifecycle {
  opened?(generation: number): void;
  sourcesReady?(generation: number): void;
  closed?(restoreFocus: boolean, trigger: HTMLElement | null, generation: number): void;
}
export interface EmailChangeOpening {
  generation: number;
  mode: 'single' | 'bulk';
  account: EmailChangeAccount | null;
  accountIds: readonly string[];
  context: AccountActionContext;
  trigger: HTMLElement | null;
  controller: AbortController;
  submitting: boolean;
}

export function cloneAndFreezeEmailChange<T>(value: T): T {
  return frozenCopy(JSON.parse(JSON.stringify(value)) as T);
}

export function emailChangeErrorMessage(error: unknown): string {
  return error && typeof error === 'object' && 'message' in error
    ? String(error.message)
    : '请求失败，请稍后重试';
}

export function emailChangeIdsFrom(context: AccountActionContext): string[] {
  return [
    ...new Set(
      (Array.isArray(context?.accountIds) ? context.accountIds : [])
        .map(Number)
        .filter((id) => Number.isSafeInteger(id) && id > 0)
        .map(String),
    ),
  ];
}

export function hasAcceptedEmailChangeTask(
  result: Record<string, unknown>,
  mode: 'single' | 'bulk',
): boolean {
  if (mode === 'single') return true;
  const arrays = ['started', 'queued', 'reused']
    .filter((field) => ownProperty(result, field))
    .map((field) => result[field]);
  if (arrays.length) return arrays.some((value) => Array.isArray(value) && value.length > 0);
  const counts = ['started_count', 'queued_count', 'reused_count']
    .filter((field) => ownProperty(result, field))
    .map((field) => Number(result[field]));
  if (counts.length) return counts.some((value) => Number.isFinite(value) && value > 0);
  return result.accepted !== false;
}

function hasUnqueuedReason(result: Record<string, unknown>): boolean {
  for (const field of ['skipped', 'failed']) {
    for (const raw of Array.isArray(result[field]) ? result[field] : []) {
      if (!raw || typeof raw !== 'object' || Array.isArray(raw)) continue;
      const item = raw as Record<string, unknown>;
      if (['reason', 'error', 'error_code'].some((key) => String(item[key] || '').trim())) return true;
    }
  }
  return false;
}

export function formatEmailChangeNotice(result: Record<string, unknown>, mode: 'single' | 'bulk'): string {
  if (mode !== 'bulk') {
    return String(result.message || `邮箱换绑已入队 · 任务 #${result.task_id || '-'}`);
  }
  const started = Number(result.started_count ?? (Array.isArray(result.started) ? result.started.length : 0));
  const skipped = Number(result.skipped_count ?? (Array.isArray(result.skipped) ? result.skipped.length : 0));
  const failed = Number(result.failed_count ?? (Array.isArray(result.failed) ? result.failed.length : 0));
  const unqueued = skipped + failed;
  const reasons = unqueued && hasUnqueuedReason(result) ? accountBulkUnqueuedReasons(result) : '';
  return `批量换绑已入队 ${started} 个${unqueued ? `，跳过 ${unqueued} 个${reasons}` : ''}`;
}
