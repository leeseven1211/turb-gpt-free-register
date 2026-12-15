import { readTeamBindingAccounts, parseTeamBindingAccounts } from '../../api/teamBindingAccounts';
import { isAbortError, type TeamBindingState } from './teamBindingState';

export function useTeamBindingAccounts(state: TeamBindingState) {
  const {
    isActiveDialog,
    searchQuery,
    accountsLoading,
    accountsError,
    accounts,
    selectedAccountId,
    isCurrentManager,
  } = state;
  let searchController: AbortController | null = null;
  let searchDebounceTimer: number | null = null;

  function clearSearchTimer() {
    if (searchDebounceTimer !== null) {
      window.clearTimeout(searchDebounceTimer);
      searchDebounceTimer = null;
    }
  }

  function abortSearch() {
    clearSearchTimer();
    if (searchController) {
      searchController.abort();
      searchController = null;
    }
  }

  async function fetchAccounts() {
    if (!isActiveDialog.value) return;
    abortSearch();
    const controller = new AbortController();
    searchController = controller;
    accountsLoading.value = true;
    accountsError.value = '';

    try {
      const result = await readTeamBindingAccounts(searchQuery.value, controller.signal);
      if (!result) return;
      if (controller.signal.aborted || searchController !== controller || !isActiveDialog.value) return;
      const mapped = parseTeamBindingAccounts(result);
      accounts.value = mapped;

      if (!selectedAccountId.value && mapped.length === 1 && !isCurrentManager(mapped[0]!)) {
        selectedAccountId.value = mapped[0]!.id;
      }
    } catch (err) {
      if (isAbortError(err) || controller.signal.aborted || searchController !== controller) return;
      accountsError.value = err instanceof Error ? err.message : '加载账号列表失败';
    } finally {
      if (searchController === controller) {
        searchController = null;
        accountsLoading.value = false;
      }
    }
  }

  function scheduleSearch() {
    if (searchDebounceTimer !== null) {
      window.clearTimeout(searchDebounceTimer);
    }
    searchDebounceTimer = window.setTimeout(() => {
      searchDebounceTimer = null;
      void fetchAccounts();
    }, 260);
  }

  function clearSearch() {
    searchQuery.value = '';
    void fetchAccounts();
  }

  return {
    fetchAccounts,
    scheduleSearch,
    clearSearch,
    abortSearch,
    clearSearchTimer,
    hasSearchController: () => searchController !== null,
  };
}
