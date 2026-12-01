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

export function accountScopeLabel(archived: string, plusScope: string = 'all'): string {
  const archiveLabel = archived === 'only' ? '已归档账号' : archived === 'all' ? '全部账号' : '未归档账号';
  if (plusScope === 'non_plus') return `${archiveLabel}（不含 Plus）`;
  if (plusScope === 'plus') {
    if (archived === 'all') return 'Plus 账号（含已归档）';
    return `${archived === 'only' ? '已归档' : '未归档'} Plus 账号`;
  }
  return archiveLabel;
}
