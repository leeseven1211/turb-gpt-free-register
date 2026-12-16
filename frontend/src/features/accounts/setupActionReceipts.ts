import { accountBulkUnqueuedReasons } from './useC2aReimport';
import { accountTaskReference } from './taskNavigation';
import type { AccountActionContext } from './useAccounts';
import { frozenCopy, parseAccountResponseRecord, parseStrictAccountIds } from './accountActionShared';
import type { RegistrationRetryEntry, RegistrationRetryReceipt } from './setupActionContracts';

export function setupEntries(value: unknown): RegistrationRetryEntry[] {
  if (value == null) return [];
  if (!Array.isArray(value)) throw new Error('服务端响应格式无效');
  return value.map((item) => parseAccountResponseRecord(item, false));
}

export function setupCount(value: unknown): number {
  const result = Number(value || 0);
  if (!Number.isSafeInteger(result) || result < 0) throw new Error('服务端响应格式无效');
  return result;
}

export function snapshotSetupContext(source: AccountActionContext): AccountActionContext {
  const accountIds = parseStrictAccountIds(source);
  return frozenCopy({
    accountIds,
    expectedEmails: source.expectedEmails,
    querySnapshot: source.querySnapshot,
    archived: source.archived,
    rowHints: source.rowHints,
  });
}

export function buildRetryReceipt(result: Record<string, unknown>): RegistrationRetryReceipt {
  const started = setupEntries(result.started),
    reused = setupEntries(result.reused),
    skipped = setupEntries(result.skipped);
  return frozenCopy({
    started,
    reused,
    skipped,
    started_count: setupCount(result.started_count ?? started.length),
    reused_count: setupCount(result.reused_count ?? reused.length),
    skipped_count: setupCount(result.skipped_count ?? skipped.length),
  });
}

export function retryReceiptSummary(result: RegistrationRetryReceipt): string {
  return `注册重跑：已创建 ${result.started_count} 个，进行中 ${result.reused_count} 个，跳过 ${result.skipped_count} 个`;
}

const retryTaskTypes: Readonly<Record<string, string>> = {
  registration: 'registration',
  registration_resume: 'registration_resume',
  codex: 'codex_retry',
  twofa: 'account_setup_retry',
  plan_check: 'plan_check',
};

function resultRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

export function setupUnqueuedReasons(result: Record<string, unknown>): string {
  return ['skipped', 'failed'].some(
    (field) =>
      (Array.isArray(result[field]) && result[field].length > 0) || Number(result[`${field}_count`] || 0) > 0,
  )
    ? accountBulkUnqueuedReasons(result)
    : '';
}

export function hasAcceptedSetupResult(
  value: unknown,
  fields: readonly string[] = ['started', 'queued', 'reused'],
  allowAcceptedFallback = false,
): boolean {
  const result = resultRecord(value);
  if (!result) return false;
  if (accountTaskReference(value)) return true;
  const hasAcceptedEntries =
    fields.some((field) => Array.isArray(result[field]) && result[field].length > 0) ||
    fields.some((field) => Number(result[`${field}_count`] || 0) > 0);
  return hasAcceptedEntries || (result.accepted === true && allowAcceptedFallback);
}

export function acceptedRetryActions(value: unknown): string[] {
  const result = resultRecord(value);
  if (!result) return [];
  const values = [
    result.retry_action,
    ...['started', 'reused'].flatMap((field) =>
      Array.isArray(result[field]) ? result[field].map((item) => resultRecord(item)?.retry_action) : [],
    ),
  ];
  return [
    ...new Set(
      values
        .filter((item): item is string => typeof item === 'string' && item in retryTaskTypes)
        .map((item) => retryTaskTypes[item]),
    ),
  ];
}

export function actionTaskTypes(result: unknown, fallback: string, bulk: boolean): string {
  const value = resultRecord(result);
  if (!bulk) return value?.registration_resume ? 'registration_resume' : fallback;
  const started = Array.isArray(value?.started) ? value.started : [];
  const types = new Set<string>();
  if (started.length) {
    if (started.some((item) => resultRecord(item)?.registration_resume)) types.add('registration_resume');
    if (started.some((item) => !resultRecord(item)?.registration_resume)) types.add(fallback);
  } else if (Number(value?.started_count || 0) > 0) {
    types.add(fallback);
  }
  return [...types].join(',');
}
