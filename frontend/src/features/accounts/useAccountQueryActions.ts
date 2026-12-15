import type { ComputedRef, Ref, ShallowRef } from 'vue';
import type { AccountSearchTerm } from '../../api/accounts';
import { accountQuerySignature } from '../../api/accounts/query';
import type { AccountListView, AccountQueryAdapter, AccountQuerySpec } from './queryAdapter';
import { copy } from './accountListModel';

interface AccountQueryActionsDeps {
  adapter: AccountQueryAdapter;
  query: ShallowRef<AccountQuerySpec>;
  page: Ref<number>;
  size: Ref<number>;
  pages: ComputedRef<number>;
  draftSearch: Ref<string>;
  error: Ref<string>;
  invalidSearch: Ref<boolean>;
  clearSelection: () => void;
  clearInvalidQuery: () => void;
  requestRefresh: (delay?: number, reuseFacets?: boolean) => void;
  isDisposed: () => boolean;
}

export function useAccountQueryActions(deps: AccountQueryActionsDeps) {
  let composing = false;
  let searchTimer: ReturnType<typeof setTimeout> | undefined;

  function commitQuery(raw: object, delay = 0) {
    if (deps.isDisposed()) return;
    const next = deps.adapter.normalize(raw);
    clearTimeout(searchTimer);
    searchTimer = undefined;
    const sameFilters =
      accountQuerySignature(deps.adapter, next) === accountQuerySignature(deps.adapter, deps.query.value);
    if (sameFilters && next.limit === deps.query.value.limit) {
      deps.draftSearch.value = next.q;
      return;
    }
    deps.query.value = copy(next);
    deps.draftSearch.value = next.q;
    deps.page.value = 1;
    deps.clearSelection();
    deps.invalidSearch.value = false;
    deps.error.value = '';
    deps.clearInvalidQuery();
    deps.requestRefresh(delay);
  }

  function updateQuery(patch: Partial<AccountQuerySpec>, delay = 0) {
    commitQuery({ ...copy(deps.query.value), ...copy(patch) }, delay);
  }

  function updateFilters(patch: Partial<AccountQuerySpec['filters']>, delay = 0) {
    updateQuery({ filters: { ...copy(deps.query.value.filters), ...copy(patch) } }, delay);
  }

  function setViewScope(view: AccountListView) {
    const scope = deps.adapter.viewScope(view);
    const switchingPlus = (scope.plus_scope === 'plus') !== (deps.query.value.plus_scope === 'plus');
    updateQuery(switchingPlus ? { ...scope, plan: [] } : scope);
  }

  function resetFilters() {
    const { archived, team_scope, plus_scope } = deps.query.value;
    commitQuery(deps.adapter.normalize({ archived, team_scope, plus_scope }));
  }

  function setPage(value: number) {
    if (deps.isDisposed() || !Number.isFinite(value)) return;
    const next = Math.min(deps.pages.value, Math.max(1, Math.floor(value)));
    if (next !== deps.page.value) {
      deps.page.value = next;
      deps.requestRefresh(0, true);
    }
  }

  function setSize(value: number) {
    if (deps.isDisposed() || !Number.isFinite(value) || value < 1) return;
    const next = Math.min(500, Math.floor(value));
    if (next !== deps.size.value) {
      deps.size.value = next;
      deps.page.value = 1;
      deps.requestRefresh(0, true);
    }
  }

  function setSearchDraft(value: string) {
    deps.draftSearch.value = value;
    clearTimeout(searchTimer);
    searchTimer = undefined;
    if (!composing && !deps.isDisposed())
      searchTimer = setTimeout(() => {
        updateQuery({ q: deps.draftSearch.value });
      }, 250);
  }

  function compositionStart() {
    composing = true;
    clearTimeout(searchTimer);
    searchTimer = undefined;
  }

  function compositionEnd(value: string) {
    composing = false;
    setSearchDraft(value);
  }

  function submitSearch() {
    if (!composing) {
      clearTimeout(searchTimer);
      updateQuery({ q: deps.draftSearch.value });
    }
  }

  function clearSearch() {
    composing = false;
    clearTimeout(searchTimer);
    updateQuery({ q: '' });
  }

  function removeSearchTerm(term: AccountSearchTerm) {
    updateQuery({ q: term.query_without });
  }

  function disposeSearch() {
    clearTimeout(searchTimer);
  }

  return {
    commitQuery,
    updateQuery,
    updateFilters,
    setViewScope,
    resetFilters,
    setPage,
    setSize,
    setSearchDraft,
    compositionStart,
    compositionEnd,
    submitSearch,
    clearSearch,
    removeSearchTerm,
    disposeSearch,
  };
}
