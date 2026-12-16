import metadata from '../../generated/account-filter-metadata.json';
import type { AccountListView, AccountQueryAdapter, AccountQuerySpec } from './queryAdapter';

type MetadataField = {
  label: string;
  type: string;
  group: string;
  labels: Record<string, string>;
};

const metadataFields = metadata.fields as unknown as Record<string, MetadataField>;

const fieldDefinitions: ReadonlyArray<readonly [string, string, string?]> = [
  ['id', 'accountIdFilterV2'],
  ['source', 'accountSourceFilterV2', '邮箱来源'],
  ['registration_driver', 'accountRegistrationDriverFilterV2'],
  ['token', 'accountTokenFilterV2', 'Token 状态'],
  ['password', 'accountPasswordFilterV2', '账号密码'],
  ['quota', 'accountQuotaFilterV2'],
  ['promotion', 'accountTrialFilterV2'],
  ['totp', 'accountTotpFilterV2'],
  ['codex', 'accountCodexFilterV2', 'Codex 状态'],
  ['account_status', 'accountStatusFilterV2'],
  ['email_status', 'accountEmailStatusFilterV2'],
];

export const accountQueryFields = fieldDefinitions.map(([key, controlId, label]) => ({
  key,
  label: label || metadataFields[key]!.label,
  controlId,
  type: metadataFields[key]!.type === 'text' ? 'text' : 'select',
}));

const queryKeys = [
  ...new Set([...accountQueryFields.map((field) => field.key), ...Object.keys(metadataFields)]),
];

function normalizeValues(value: unknown): string[] {
  const list = Array.isArray(value) ? value : String(value ?? '').split(',');
  return [...new Set(list.map(String).filter(Boolean))].sort();
}

export function viewScope(
  view: AccountListView,
): Pick<AccountQuerySpec, 'archived' | 'team_scope' | 'plus_scope'> {
  if (view === 'archived') return { archived: 'only', team_scope: 'all', plus_scope: 'all' };
  if (view === 'plus') return { archived: '0', team_scope: 'all', plus_scope: 'plus' };
  if (view === 'team') return { archived: '0', team_scope: 'team', plus_scope: 'all' };
  return { archived: '0', team_scope: 'non_team', plus_scope: 'non_plus' };
}

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === 'object' ? (value as Record<string, unknown>) : {};
}

export function normalizeAccountQuery(raw: object = {}): AccountQuerySpec {
  const source = asRecord(raw);
  const rawFilters = asRecord(source.filters);
  const filters: Record<string, string | string[]> = {};
  for (const key of queryKeys) {
    const value = rawFilters[key] !== undefined ? rawFilters[key] : source[key];
    if (metadataFields[key]!.type === 'text') {
      filters[key] = String(key === 'id' ? value || '' : (value ?? '')).trim();
    } else {
      filters[key] = normalizeValues(value);
    }
  }
  const teamScope = String(source.team_scope || '').trim() || 'all';
  const plusScope = String(source.plus_scope || '').trim() || 'all';
  const limitValue = source.limit;
  return {
    schema_version: 1,
    entity: 'account',
    archived: String(source.archived || '0'),
    team_scope: teamScope as AccountQuerySpec['team_scope'],
    plus_scope: plusScope as AccountQuerySpec['plus_scope'],
    q: String(source.q || '').trim(),
    date_from: String(source.date_from || ''),
    date_to: String(source.date_to || ''),
    plan: normalizeValues(source.plan),
    filters: filters as unknown as AccountQuerySpec['filters'],
    order: [{ field: 'id', direction: 'desc' }],
    limit: limitValue === '' || limitValue == null ? null : Number(limitValue),
  };
}

export function fromLegacyAccountQuery(params: URLSearchParams | string): AccountQuerySpec {
  const parsed = params instanceof URLSearchParams ? params : new URLSearchParams(params);
  return normalizeAccountQuery(Object.fromEntries(parsed));
}

export function toLegacyAccountQuery(
  raw: AccountQuerySpec | object,
  paging: Record<string, string | number> = {},
): URLSearchParams {
  const query = normalizeAccountQuery(raw);
  const params = new URLSearchParams();
  Object.entries(paging).forEach(([key, value]) => params.set(key, String(value)));
  params.set('archived', query.archived);
  params.set('q', query.q);
  params.set('date_from', query.date_from);
  params.set('date_to', query.date_to);
  if (query.team_scope && query.team_scope !== 'all') params.set('team_scope', query.team_scope);
  if (query.plus_scope !== 'all') params.set('plus_scope', query.plus_scope);
  params.set('email', query.filters.email);
  params.set('plan', query.plan.join(','));
  const filtersRecord = query.filters as unknown as Record<string, string | string[] | undefined>;
  for (const key of queryKeys) {
    if (key === 'email') continue;
    const value = filtersRecord[key];
    params.set(key, Array.isArray(value) ? value.join(',') : String(value ?? ''));
  }
  return params;
}

export const accountQuery: AccountQueryAdapter = {
  viewScope,
  normalize: normalizeAccountQuery,
  fromLegacy: fromLegacyAccountQuery,
  toLegacy: toLegacyAccountQuery,
};
