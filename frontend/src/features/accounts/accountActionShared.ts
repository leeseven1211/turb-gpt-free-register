import type { AccountActionContext } from './useAccounts';

export const ownProperty = (value: object, key: string) => Object.prototype.hasOwnProperty.call(value, key);

export function splitActionDescriptor(descriptor: string): {
  name: string;
  value: string;
  hasValue: boolean;
} {
  const separator = descriptor.indexOf(':');
  return separator < 0
    ? { name: descriptor, value: '', hasValue: false }
    : { name: descriptor.slice(0, separator), value: descriptor.slice(separator + 1), hasValue: true };
}

export function parseAccountResponseRecord(value: unknown, checkEnvelope = true): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('服务端响应格式无效');
  const result = value as Record<string, unknown>;
  if (checkEnvelope && result.ok === false)
    throw new Error(typeof result.error === 'string' ? result.error : '请求失败');
  return result;
}

export function parseStrictAccountIds(context: AccountActionContext): string[] {
  if (!Array.isArray(context?.accountIds)) throw new Error('账号动作上下文不可用，请刷新后重试');
  return [
    ...new Set(
      context.accountIds.map((id) => {
        if (typeof id !== 'string' || !/^[1-9]\d*$/.test(id) || !Number.isSafeInteger(Number(id)))
          throw new Error('账号 ID 无效');
        return id;
      }),
    ),
  ];
}

export function frozenCopy<T>(value: T): T {
  if (Array.isArray(value)) return Object.freeze(value.map(frozenCopy)) as T;
  if (value && typeof value === 'object')
    return Object.freeze(
      Object.fromEntries(Object.entries(value).map(([key, item]) => [key, frozenCopy(item)])),
    ) as T;
  return value;
}

export function actionErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : '请求失败，请稍后重试。';
}
