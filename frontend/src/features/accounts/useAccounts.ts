import { computed, onScopeDispose, readonly, ref, shallowRef, watch } from 'vue';
import type {
  AccountFacets,
  AccountQueueSettings,
  AccountSearchTerm,
  AccountsReadApi,
} from '../../api/accounts';
import { accountQuerySignature } from '../../api/accounts/query';
import { useVisibilityGate } from '../../shared/useVisibilityGate';
import type { AccountQueryAdapter } from './queryAdapter';

import { type AccountViewRow } from './accountListModel';
import { createAccountFacetCache } from './accountFacetCache';
import { useAccountSelection } from './useAccountSelection';
import { useAccountPlanDetails } from './useAccountPlanDetails';
import { useAccountReads } from './useAccountReads';
import { useAccountQueryActions } from './useAccountQueryActions';
export type {
  AccountViewRow,
  AccountSelectionSnapshot,
  AccountPlanDetailsSnapshot,
  AccountActionContext,
} from './accountListModel';

/** One owner for the committed query, current page, cross-page selection and detail reads. */
export function useAccounts(adapter: AccountQueryAdapter, api: AccountsReadApi) {
  const query = shallowRef(adapter.normalize());
  const items = shallowRef<AccountViewRow[]>([]),
    facets = shallowRef<AccountFacets>({});
  const searchTerms = shallowRef<AccountSearchTerm[]>([]),
    queue = shallowRef<AccountQueueSettings | null>(null);
  const total = ref(0),
    page = ref(1),
    size = ref(20),
    loading = ref(false),
    polling = ref(false);
  const visible = ref(false),
    error = ref(''),
    invalidSearch = ref(false),
    draftSearch = ref('');
  const renderedSignature = ref('');
  const pages = computed(() => Math.max(1, Math.ceil(total.value / size.value)));
  const signature = computed(() =>
    accountQuerySignature(adapter, query.value, { page: page.value, pageSize: size.value }),
  );
  const stale = computed(() => renderedSignature.value !== signature.value);
  let disposed = false;
  const browserVisible = useVisibilityGate(() => true);
  const documentVisible = () => browserVisible.value;
  const canRead = () => !disposed && visible.value && browserVisible.value;

  const selection = useAccountSelection({ query, items, stale, invalidSearch, isDisposed: () => disposed });
  const planDetails = useAccountPlanDetails(api, items, canRead);
  const facetCache = createAccountFacetCache();
  const reads = useAccountReads({
    adapter,
    api,
    query,
    items,
    facets,
    searchTerms,
    queue,
    total,
    page,
    size,
    visible,
    loading,
    polling,
    error,
    invalidSearch,
    renderedSignature,
    signature,
    stale,
    canRead,
    documentVisible,
    planDetails,
    facetCache,
  });
  const queryActions = useAccountQueryActions({
    adapter,
    query,
    page,
    size,
    pages,
    draftSearch,
    error,
    invalidSearch,
    clearSelection: selection.clearSelection,
    clearInvalidQuery: reads.clearInvalidQuery,
    requestRefresh: reads.requestRefresh,
    isDisposed: () => disposed,
  });

  function setVisible(value: boolean) {
    if (!disposed) reads.setVisible(value);
  }

  watch(browserVisible, () => reads.visibilityChanged(), { flush: 'sync' });
  onScopeDispose(() => {
    disposed = true;
    reads.invalidate();
    queryActions.disposeSearch();
    planDetails.disposeDetails();
  });

  return {
    query: readonly(query),
    items: readonly(items),
    facets: readonly(facets),
    searchTerms: readonly(searchTerms),
    queue: readonly(queue),
    total: readonly(total),
    page: readonly(page),
    size: readonly(size),
    pages,
    selected: readonly(selection.selected),
    selectedEmails: readonly(selection.selectedEmails),
    loading: readonly(loading),
    polling: readonly(polling),
    visible: readonly(visible),
    error: readonly(error),
    invalidSearch: readonly(invalidSearch),
    draftSearch: readonly(draftSearch),
    renderedSignature: readonly(renderedSignature),
    signature,
    stale,
    pageSelected: selection.pageSelected,
    pageIndeterminate: selection.pageIndeterminate,
    refresh: reads.refresh,
    pollStatuses: reads.pollStatuses,
    setVisible,
    setPage: queryActions.setPage,
    setSize: queryActions.setSize,
    setViewScope: queryActions.setViewScope,
    commitQuery: queryActions.commitQuery,
    updateQuery: queryActions.updateQuery,
    updateFilters: queryActions.updateFilters,
    resetFilters: queryActions.resetFilters,
    setSearchDraft: queryActions.setSearchDraft,
    compositionStart: queryActions.compositionStart,
    compositionEnd: queryActions.compositionEnd,
    submitSearch: queryActions.submitSearch,
    clearSearch: queryActions.clearSearch,
    removeSearchTerm: queryActions.removeSearchTerm,
    toggle: selection.toggle,
    togglePage: selection.togglePage,
    clearSelection: selection.clearSelection,
    removeAcknowledgedSelection: selection.removeAcknowledgedSelection,
    getAccountSelectionSnapshot: selection.getAccountSelectionSnapshot,
    getActionContext: selection.getActionContext,
    getRowSnapshot: selection.getRowSnapshot,
    openPlanDetailsConsumer: planDetails.openPlanDetailsConsumer,
    loadPlanDetails: planDetails.loadPlanDetails,
  };
}
