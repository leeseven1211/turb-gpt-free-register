import type { AccountActionContext } from './useAccounts';
import { parseAccountResponseRecord, splitActionDescriptor } from './accountActionShared';

export interface LocalAccountMutationDependencies {
  request(path: string, options?: RequestInit): Promise<unknown>;
  notify(message: string): void;
  confirm?(message: string): boolean | Promise<boolean>;
  prompt?(message: string, initial: string): string | null | Promise<string | null>;
  refresh(context: AccountActionContext): void | Promise<unknown>;
  refreshSummary(): void | Promise<unknown>;
  removeAcknowledgedSelection(ids: readonly string[], context: AccountActionContext): void;
  clearSelection(context: AccountActionContext): void;
  selectionChanged?(context: AccountActionContext): void;
  canInvoke?(descriptor: string, trigger: HTMLElement | null): boolean;
  beginBusy?(descriptor: string, trigger: HTMLElement | null, label?: string): (() => void) | void;
}

export const localMutationErrorMessage = (error: unknown) =>
  error && typeof error === 'object' && 'message' in error ? String(error.message) : '请求失败，请稍后重试。';

export function isLocalMutationSupported(descriptor: string) {
  const { name, value, hasValue } = splitActionDescriptor(descriptor);
  if (['account-archive', 'account-email-invalid'].includes(name)) return value === '0' || value === '1';
  if (name === 'setAccountsEmailInvalid') return !hasValue || value === '0' || value === '1';
  return (
    !hasValue &&
    [
      'account-delete',
      'account-restore',
      'archiveSelectedAccounts',
      'restoreSelectedAccounts',
      'deleteSelectedAccounts',
      'deleteDeactivatedAccounts',
    ].includes(name)
  );
}

export function mutationIntegerCount(value: unknown): number {
  const count = Number(value);
  if (
    value == null ||
    value === '' ||
    typeof value === 'boolean' ||
    !Number.isSafeInteger(count) ||
    count < 0
  )
    throw new Error('服务端响应格式无效');
  return count;
}

export function localMutationIdsFrom(context: AccountActionContext): (number | string)[] {
  if (!Array.isArray(context?.accountIds)) throw new Error('账号动作上下文不可用，请刷新后重试');
  return [
    ...new Set(
      context.accountIds.map((id) => {
        if (typeof id !== 'string' || !/^[1-9]\d*$/.test(id)) throw new Error('账号 ID 无效');
        return Number.isSafeInteger(Number(id)) ? Number(id) : id;
      }),
    ),
  ];
}

export function acceptedMutationIds(value: unknown, ids: readonly (number | string)[]): string[] {
  if (!Array.isArray(value)) throw new Error('服务端响应格式无效');
  const allowed = new Set(ids.map(String));
  return [
    ...new Set(
      value
        .map((item) => parseAccountResponseRecord(item).id)
        .filter(
          (id) =>
            ((typeof id === 'number' && Number.isSafeInteger(id)) || typeof id === 'string') &&
            allowed.has(String(id)),
        )
        .map(String),
    ),
  ];
}

export function keyForLocalMutation(descriptor: string, context: AccountActionContext) {
  if (descriptor.startsWith('account-')) return JSON.stringify([descriptor, ...context.accountIds]);
  return descriptor === 'restoreSelectedAccounts'
    ? 'archiveSelectedAccounts'
    : splitActionDescriptor(descriptor).name;
}

export function initialMutationErrorPrefix(name: string, wholeScope: boolean, emailInvalid: boolean): string {
  if (wholeScope) return '删除请求失败，请刷新核实：';
  if (emailInvalid) return '更新邮箱失效标记失败: ';
  if (name === 'account-restore') return '恢复账号失败: ';
  if (name === 'deleteSelectedAccounts') return '批量删除失败: ';
  return '删除失败: ';
}
