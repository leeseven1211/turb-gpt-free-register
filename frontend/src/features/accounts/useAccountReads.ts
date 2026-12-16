import { nextTick, type ComputedRef, type Ref, type ShallowRef } from 'vue';
import { ApiError, isAbort } from '../../api/client';
import { useAbortableRequest } from '../../shared/useAbortableRequest';
import type {
  AccountFacets,
  AccountQueueSettings,
  AccountRow,
  AccountSearchTerm,
  AccountsReadApi,
} from '../../api/accounts';
import { accountQuerySignature } from '../../api/accounts/query';
import type { AccountQueryAdapter, AccountQuerySpec } from './queryAdapter';
import { copy, type AccountViewRow } from './accountListModel';
import { keepSelectedFacets, type createAccountFacetCache } from './accountFacetCache';
import type { useAccountPlanDetails } from './useAccountPlanDetails';

interface AccountReadsDeps {
  adapter: AccountQueryAdapter;
  api: AccountsReadApi;
  query: ShallowRef<AccountQuerySpec>;
  items: ShallowRef<AccountViewRow[]>;
  facets: ShallowRef<AccountFacets>;
  searchTerms: ShallowRef<AccountSearchTerm[]>;
  queue: ShallowRef<AccountQueueSettings | null>;
  total: Ref<number>;
  page: Ref<number>;
  size: Ref<number>;
  visible: Ref<boolean>;
  loading: Ref<boolean>;
  polling: Ref<boolean>;
  error: Ref<string>;
  invalidSearch: Ref<boolean>;
  renderedSignature: Ref<string>;
  signature: ComputedRef<string>;
  stale: ComputedRef<boolean>;
  canRead: () => boolean;
  documentVisible: () => boolean;
  planDetails: ReturnType<typeof useAccountPlanDetails>;
  facetCache: ReturnType<typeof createAccountFacetCache>;
}

export function useAccountReads(deps: AccountReadsDeps) {
  let epoch = 0,
    refreshTicket = 0;
  const listRequest = useAbortableRequest();
  const statusRequest = useAbortableRequest();
  let pollTimer: ReturnType<typeof setTimeout> | undefined,
    refreshTimer: ReturnType<typeof setTimeout> | undefined;
  let statusRevision = '',
    invalidQuery: string | undefined;

  const current = (generation: number, key: string) =>
    generation === epoch && key === deps.signature.value && deps.canRead();

  function invalidate() {
    ++epoch;
    ++refreshTicket;
    listRequest.cancel();
    statusRequest.cancel();
    clearTimeout(pollTimer);
    clearTimeout(refreshTimer);
    pollTimer = refreshTimer = undefined;
    deps.loading.value = deps.polling.value = false;
  }

  function schedulePoll() {
    clearTimeout(pollTimer);
    pollTimer = undefined;
    if (deps.canRead() && invalidQuery !== deps.query.value.q)
      pollTimer = setTimeout(() => {
        void pollStatuses();
      }, 5000);
  }

  function applyInvalidSearchState(message: string) {
    invalidQuery = deps.query.value.q;
    deps.invalidSearch.value = true;
    deps.error.value = message;
    deps.facetCache.reset();
    deps.items.value = [];
    deps.total.value = 0;
    deps.searchTerms.value = [];
    deps.facets.value = {};
    deps.planDetails.pruneDetails();
  }

  function acceptFullRows(rows: AccountRow[]) {
    deps.items.value = copy(rows);
    for (const row of deps.items.value) {
      deps.planDetails.acceptFullRow(row);
    }
    deps.planDetails.pruneDetails();
  }

  async function readPage(reuseFacets: boolean): Promise<void> {
    invalidate();
    if (!deps.canRead()) return;
    const generation = epoch,
      request = listRequest.start();
    const filter = accountQuerySignature(deps.adapter, deps.query.value);
    const includeFacets = deps.facetCache.shouldFetch(reuseFacets, filter);
    let freshFacets: { values: AccountFacets; readAt: number } | undefined;
    deps.loading.value = true;
    try {
      for (let correction = 0; correction < 2; correction++) {
        const key = deps.signature.value,
          spec = copy(deps.query.value),
          requestedPage = deps.page.value,
          requestedSize = deps.size.value;
        const needsFacets = includeFacets && !freshFacets;
        const result = await deps.api.list(spec, requestedPage, requestedSize, request.signal, {
          includeFacets: needsFacets,
        });
        if (!current(generation, key) || !request.isCurrent()) return;
        if (needsFacets) freshFacets = { values: result.facets, readAt: Date.now() };
        const lastPage = Math.max(1, Math.ceil(result.total / requestedSize));
        if (requestedPage > lastPage) {
          deps.page.value = lastPage;
          if (!correction) continue;
          deps.error.value = '列表范围已变化，请刷新后重试';
          return;
        }
        if (freshFacets) {
          deps.facets.value = keepSelectedFacets(deps.query.value, freshFacets.values);
          deps.facetCache.commit(filter, freshFacets.readAt);
        }
        acceptFullRows(result.items);
        deps.total.value = result.total;
        deps.searchTerms.value = copy(result.search_terms);
        deps.renderedSignature.value = key;
        statusRevision = '';
        deps.error.value = '';
        deps.invalidSearch.value = false;
        invalidQuery = undefined;
        return;
      }
    } catch (cause) {
      if (generation !== epoch || !request.isCurrent() || !deps.canRead() || isAbort(cause)) return;
      const message = cause instanceof Error ? cause.message : '加载账号失败';
      if (cause instanceof ApiError && cause.code === 'account_search_invalid')
        applyInvalidSearchState(message);
      else deps.error.value = message;
    } finally {
      request.finish();
      if (generation === epoch) {
        deps.loading.value = false;
        schedulePoll();
      }
    }
  }

  function refresh(): Promise<void> {
    return readPage(false);
  }

  // 仅当本轮已确认当前页状态时返回 true。
  async function pollStatuses(): Promise<boolean> {
    clearTimeout(pollTimer);
    pollTimer = undefined;
    if (
      !deps.canRead() ||
      deps.loading.value ||
      deps.polling.value ||
      deps.stale.value ||
      invalidQuery === deps.query.value.q
    ) {
      schedulePoll();
      return false;
    }
    const generation = epoch,
      key = deps.signature.value,
      request = statusRequest.start();
    deps.polling.value = true;
    try {
      const result = await deps.api.statuses(
        copy(deps.query.value),
        deps.page.value,
        deps.size.value,
        request.signal,
      );
      if (!current(generation, key) || !request.isCurrent()) return false;
      const byId = new Map(deps.items.value.map((row) => [String(row.id), row]));
      if (
        result.total !== deps.total.value ||
        result.items.length !== deps.items.value.length ||
        result.items.some((row, index) => String(row.id) !== String(deps.items.value[index]?.id)) ||
        new Set(result.items.map((row) => row.id)).size !== result.items.length
      ) {
        await refresh();
        return false;
      }
      deps.queue.value = copy(result.queue);
      const active = (value: unknown) => value === 'queued' || value === 'running';
      let needsReload = false;
      if (statusRevision !== result.revision) {
        deps.items.value = result.items.map((incoming) => {
          const row = byId.get(String(incoming.id))!;
          if (active(row.plan_check_status) && !active(incoming.plan_check_status)) needsReload = true;
          return deps.planDetails.applyStatus(row, incoming, result.status_fields);
        });
        statusRevision = result.revision;
      }
      if (!current(generation, key) || !request.isCurrent()) return false;
      if (needsReload) {
        await refresh();
        return false;
      }
      return true;
    } catch (cause) {
      if (
        current(generation, key) &&
        request.isCurrent() &&
        cause instanceof ApiError &&
        cause.code === 'account_search_invalid'
      ) {
        applyInvalidSearchState(cause instanceof Error ? cause.message : '筛选语法无效');
      }
      // 普通轮询失败时保留现有列表。
      return false;
    } finally {
      request.finish();
      if (generation === epoch) {
        deps.polling.value = false;
        schedulePoll();
      }
    }
  }

  function requestRefresh(delay = 0, reuseFacets = false) {
    // Invalidate immediately, but read only the final synchronous page/size state.
    invalidate();
    if (!deps.canRead()) return;
    const ticket = refreshTicket;
    const execute = () => {
      if (ticket === refreshTicket && deps.canRead()) void readPage(reuseFacets);
    };
    if (delay) refreshTimer = setTimeout(execute, delay);
    else void nextTick(execute);
  }

  function clearInvalidQuery() {
    invalidQuery = undefined;
  }

  function setVisible(value: boolean) {
    if (value === deps.visible.value) return;
    deps.visible.value = value;
    if (value) requestRefresh();
    else {
      invalidate();
      deps.planDetails.hideConsumers();
    }
  }

  function visibilityChanged() {
    if (!deps.documentVisible()) {
      invalidate();
      deps.planDetails.cancelDetails();
    } else if (deps.visible.value) requestRefresh();
  }

  return {
    invalidate,
    refresh,
    pollStatuses,
    requestRefresh,
    clearInvalidQuery,
    setVisible,
    visibilityChanged,
  };
}
