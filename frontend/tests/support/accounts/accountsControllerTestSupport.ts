import { effectScope, nextTick } from 'vue';
import { afterEach, beforeEach, vi } from 'vitest';
import type {
  AccountFacets,
  AccountPlanDetailsResponse,
  AccountRow,
  AccountSearchTerm,
  AccountStatusRow,
  AccountStatusesResponse,
  AccountsListResponse,
  AccountsReadApi,
} from '../../../src/api/accounts';
import type { AccountQuerySpec } from '../../../src/features/accounts/queryAdapter';
import { useAccounts } from '../../../src/features/accounts/useAccounts';
import { accountRow as row, realAdapter } from './uiTestSupport';

const scopes: ReturnType<typeof effectScope>[] = [];
export function statusRow(id: number, fields: Partial<AccountStatusRow> = {}): AccountStatusRow {
  return {
    id,
    email: `account-${id}@example.test`,
    has_access_token: false,
    has_account_password: false,
    email_invalid: false,
    email_invalid_at: null,
    email_invalid_reason: null,
    email_invalid_source: null,
    last_password_auth_status: null,
    plan_promotion_country: null,
    plan_details_revision: 'v1',
    plan_summary: { promotions: null, countries: [] },
    ...fields,
  };
}
export function listResult(
  items: AccountRow[] = [row(1), row(2)],
  options: {
    total?: number;
    page?: number;
    size?: number;
    revision?: string;
    facets?: AccountFacets;
    terms?: AccountSearchTerm[];
  } = {},
): AccountsListResponse {
  const { total = items.length, page = 1, size = 10, revision = 'list-1', facets = {}, terms = [] } = options;
  return {
    ok: true,
    compact: true,
    items,
    total,
    page,
    page_size: size,
    offset: (page - 1) * size,
    limit: size,
    revision,
    facets,
    search_terms: terms,
  };
}
export function statusResult(
  items: AccountStatusRow[] = [statusRow(1), statusRow(2)],
  options: {
    total?: number;
    page?: number;
    size?: number;
    revision?: string;
    fields?: string[];
  } = {},
): AccountStatusesResponse {
  const { total = items.length, page = 1, size = 10, revision = 'status-1', fields = [] } = options;
  return {
    ok: true,
    items,
    total,
    page,
    page_size: size,
    offset: (page - 1) * size,
    limit: size,
    revision,
    status_fields: fields,
    queue: { workers: 1, registration_workers: 1, queue_limit: 100, min_interval: 0, jitter: 0 },
  };
}
export function detailsResult(title: string): AccountPlanDetailsResponse {
  return {
    ok: true,
    item: {
      account_promotions: [{ plan: 'plus', title }],
      promotion_query_snapshot: null,
      plan_check_country_results: [],
    },
  };
}
export async function settle() {
  await nextTick();
  for (let index = 0; index < 16; index++) await Promise.resolve();
  await nextTick();
}
export function documentHidden(hidden: boolean) {
  Object.defineProperty(document, 'hidden', { configurable: true, value: hidden });
  document.dispatchEvent(new Event('visibilitychange'));
}
type ReadCall = {
  query: AccountQuerySpec;
  page: number;
  size: number;
  params: Record<string, string>;
  signal?: AbortSignal;
  includeFacets?: boolean;
};
type DetailsCall = { id: string; signal?: AbortSignal };
export function setup() {
  const adapter = realAdapter();
  const listCalls: ReadCall[] = [];
  const statusCalls: ReadCall[] = [];
  const detailsCalls: DetailsCall[] = [];
  const handlers = {
    list: async (call: ReadCall): Promise<AccountsListResponse> =>
      listResult([row(1), row(2)], { page: call.page, size: call.size }),
    statuses: async (call: ReadCall): Promise<AccountStatusesResponse> =>
      statusResult(undefined, { page: call.page, size: call.size }),
    details: async (_call: DetailsCall): Promise<AccountPlanDetailsResponse> => detailsResult('full-details'),
  };
  function readCall(query: AccountQuerySpec, page: number, size: number, signal?: AbortSignal): ReadCall {
    return {
      query,
      page,
      size,
      signal,
      params: Object.fromEntries(adapter.toLegacy(query, { page, page_size: size })),
    };
  }
  const api: AccountsReadApi = {
    list(query, page, size, signal, options) {
      const call = { ...readCall(query, page, size, signal), includeFacets: options?.includeFacets ?? true };
      listCalls.push(call);
      return handlers.list(call);
    },
    statuses(query, page, size, signal) {
      const call = readCall(query, page, size, signal);
      statusCalls.push(call);
      return handlers.statuses(call);
    },
    planDetails(id, signal) {
      const call = { id, signal };
      detailsCalls.push(call);
      return handlers.details(call);
    },
  };
  const scope = effectScope();
  scopes.push(scope);
  const owner = scope.run(() => useAccounts(adapter, api))!;
  return { owner, adapter, scope, handlers, listCalls, statusCalls, detailsCalls };
}
beforeEach(() => {
  vi.useFakeTimers();
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
});
afterEach(() => {
  scopes.forEach((scope) => scope.stop());
  scopes.length = 0;
  vi.useRealTimers();
  vi.restoreAllMocks();
});
