import type { AccountPlanDetails, AccountRow, AccountStatusRow } from '../../api/accounts';
import type { AccountQuerySpec } from './queryAdapter';

export type AccountViewRow = Partial<Omit<AccountRow, keyof AccountStatusRow | keyof AccountPlanDetails>> &
  Partial<AccountStatusRow> &
  Partial<AccountPlanDetails> &
  Pick<
    AccountRow,
    | 'id'
    | 'email'
    | 'has_access_token'
    | 'has_account_password'
    | 'totp_enabled'
    | 'email_invalid'
    | 'email_invalid_reason'
    | 'email_invalid_at'
    | 'email_invalid_source'
    | 'plus_promo_kind'
    | 'plus_promo_eligible'
    | 'plus_trial_eligible'
    | 'plus_discount_eligible'
  >;
export interface AccountSelectionSnapshot {
  query: AccountQuerySpec;
  ids: readonly string[];
  expectedEmails: Readonly<Record<string, string>>;
  created_at: string;
  source: 'accounts';
  generation: number;
}
export interface AccountPlanDetailsSnapshot {
  accountId: string;
  revision: string;
  item: AccountPlanDetails;
}
export interface AccountActionContext {
  accountIds: readonly string[];
  expectedEmails: Readonly<Record<string, string>>;
  querySnapshot: AccountQuerySpec;
  archived: string;
  rowHints: readonly AccountViewRow[];
}
export function copy<T>(value: T): T {
  if (Array.isArray(value)) return value.map(copy) as T;
  if (value && typeof value === 'object')
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, copy(item)])) as T;
  return value;
}
function freeze<T>(value: T): T {
  if (value && typeof value === 'object') {
    Object.values(value).forEach(freeze);
    Object.freeze(value);
  }
  return value;
}
export function snapshot<T>(value: T): T {
  return freeze(copy(value));
}
export function idOf(value: string | number): string {
  const id = String(value);
  if (!/^[1-9]\d*$/.test(id) || !Number.isSafeInteger(Number(id))) throw new Error('账号 ID 无效');
  return id;
}
