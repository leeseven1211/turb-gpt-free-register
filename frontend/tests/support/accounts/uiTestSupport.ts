import type { AccountRow, AccountsListResponse, AccountsReadApi } from '../../../src/api/accounts';
import { runSharedHostScript } from '../shared/legacyHostScriptsTestSupport';
import {
  createAccountQueryAdapter,
  type AccountQueryAdapter,
} from '../../../src/features/accounts/queryAdapter';
import {
  createAccountPresentation,
  type AccountPresentation,
} from '../../../src/features/accounts/presentation';
export function realAdapter() {
  const context = { window: {} as { AccountQuery: AccountQueryAdapter }, URLSearchParams };
  runSharedHostScript('account-query.js', context);
  return createAccountQueryAdapter(context.window.AccountQuery);
}
export function accountRow(id = 1, fields: Partial<AccountRow> = {}): AccountRow {
  return {
    id,
    email: `account-${id}@example.test`,
    has_access_token: false,
    has_account_password: false,
    totp_enabled: false,
    email_invalid: false,
    email_invalid_at: null,
    email_invalid_reason: null,
    email_invalid_source: null,
    plus_promo_kind: '',
    plus_promo_eligible: false,
    plus_trial_eligible: false,
    plus_discount_eligible: false,
    ...fields,
  };
}
export function listResponse(items: AccountRow[], page = 1, size = 10, total = 30): AccountsListResponse {
  return {
    ok: true,
    compact: true,
    items,
    total,
    page,
    page_size: size,
    offset: (page - 1) * size,
    limit: size,
    revision: 'list',
    facets: {},
    search_terms: [],
  };
}
export function deferred<T>() {
  let resolve!: (value: T) => void, reject!: (error: unknown) => void;
  const promise = new Promise<T>((done, fail) => {
    resolve = done;
    reject = fail;
  });
  return { promise, resolve, reject };
}
const defaultPresentation = createAccountPresentation();
export const presentation: AccountPresentation = {
  ...defaultPresentation,
  cell(key, row) {
    const cell = defaultPresentation.cell(key, row);
    return cell.kind === 'token' ? { ...cell, copyId: 'copy-key-' + row.id } : cell;
  },
  registrationDriverLabel(value) {
    return String(value || '未记录');
  },
  facetLabel(group, value) {
    return group === 'plan' && value === 'plus' ? 'Plus' : value;
  },
  mobileSummary() {
    return '来源 · 套餐';
  },
  rowTone() {
    return 'ok';
  },
};
export function readApi() {
  const requests: { page: number; size: number; q: string; signal?: AbortSignal }[] = [];
  const api: AccountsReadApi = {
    async list(query, page, size, signal) {
      requests.push({ page, size, q: query.q, signal });
      return listResponse([accountRow(page)], page, size);
    },
    async statuses(_query, page, size) {
      return {
        ok: true,
        items: [],
        total: 0,
        page,
        page_size: size,
        offset: (page - 1) * size,
        limit: size,
        revision: 'empty',
        status_fields: [],
        queue: { workers: 1, registration_workers: 1, queue_limit: 100, min_interval: 0, jitter: 0 },
      };
    },
    async planDetails() {
      return {
        ok: true,
        item: { account_promotions: null, promotion_query_snapshot: null, plan_check_country_results: [] },
      };
    },
  };
  return { api, requests };
}
