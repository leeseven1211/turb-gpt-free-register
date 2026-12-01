import type {components} from '../../api/accounts-schema';

export type AccountQuerySpec = components['schemas']['AccountQuerySpec'];
export type AccountListView = 'active' | 'team' | 'plus' | 'archived';
export interface AccountQueryAdapter {
  viewScope(view: AccountListView): Pick<AccountQuerySpec, 'archived' | 'team_scope' | 'plus_scope'>;
  normalize(raw?: object): AccountQuerySpec;
  fromLegacy(params: URLSearchParams | string): AccountQuerySpec;
  toLegacy(raw: AccountQuerySpec, paging?: Record<string, string | number>): URLSearchParams;
}

/** The shared legacy AccountQuery remains the only normalizer/serializer. */
export function createAccountQueryAdapter(legacy: AccountQueryAdapter): AccountQueryAdapter {
  return {
    viewScope: view => legacy.viewScope(view),
    normalize: raw => legacy.normalize(raw),
    fromLegacy: params => legacy.fromLegacy(params),
    toLegacy: (raw, paging) => legacy.toLegacy(raw, paging),
  };
}

export function accountScopePayload(archived: string, plusScope = 'all', teamScope = 'all') {
  return {
    archived,
    ...(plusScope === 'all' ? {} : {plus_scope: plusScope}),
    ...(teamScope === 'all' ? {} : {team_scope: teamScope}),
  };
}

export function accountScopeLabel(archived: string, plusScope = 'all', teamScope = 'all'): string {
  const groups = [];
  if (teamScope === 'team') groups.push('Team');
  if (plusScope === 'plus') groups.push('Plus');
  const group = groups.length ? `${groups.join(' 成员中的 ')} 账号` : '账号';
  const prefix = archived === 'all' ? (groups.length ? '' : '全部') : archived === 'only' ? '已归档' : '未归档';
  const qualifiers = [];
  if (archived === 'all' && groups.length) qualifiers.push('含已归档');
  const excluded = [];
  if (plusScope === 'non_plus') excluded.push('Plus');
  if (teamScope === 'non_team') excluded.push('Team 成员');
  if (excluded.length) qualifiers.push(`不含 ${excluded.join(' 和 ')}`);
  const label = prefix && groups.length ? `${prefix} ${group}` : `${prefix}${group}`;
  return qualifiers.length ? `${label}（${qualifiers.join('，')}）` : label;
}
