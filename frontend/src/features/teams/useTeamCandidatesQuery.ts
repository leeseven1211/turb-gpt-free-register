import { computed, reactive, ref, toRefs, type ComputedRef } from 'vue';
import { getPageCount } from '../../shared/pagination';
import type { TeamCandidateDTO, TeamCandidatesQuery } from './contracts';
import { isAbortError, type TeamCandidatePickerProps } from './teamCandidatePickerState';
import { TEAM_PAGE_CHANGED_MESSAGE, useTeamPagination } from './useTeamPagination';
import { useTeamSearch } from './useTeamSearch';

const PAGE_SIZE = 20;

function defaultQuery() {
  return {
    page: 1,
    page_size: PAGE_SIZE,
    q: '',
    scopeUnassignedOnly: true,
    filterHasToken: false,
    filterHasPassword: false,
    filterTotpEnabled: false,
    filterIncludeArchived: false,
  };
}

export function useTeamCandidatesQuery(props: TeamCandidatePickerProps, active: ComputedRef<boolean>) {
  const query = reactive(defaultQuery());
  const { page, scopeUnassignedOnly, filterHasToken, filterHasPassword, filterTotpEnabled, filterIncludeArchived } = toRefs(query);
  const total = ref(0);
  const loading = ref(false);
  const loadError = ref('');
  const items = ref<TeamCandidateDTO[]>([]);
  const totalPages = computed(() => getPageCount(total.value, PAGE_SIZE));
  let loadController: AbortController | null = null;
  const pagination = useTeamPagination(query, fetchCandidates, invalidateRead);
  const search = useTeamSearch(() => query.q, commitSearch, 260);

  function invalidateRead(): void {
    loadController?.abort();
    loadController = null;
  }

  function abortCandidates(): void {
    pagination.cancel();
    invalidateRead();
    loading.value = false;
  }

  function resetCandidates(): void {
    abortCandidates();
    search.resetSearchDraft();
    Object.assign(query, defaultQuery());
    total.value = 0;
    items.value = [];
    loadError.value = '';
  }

  function resumeCandidates(): void {
    pagination.scheduleRead(search.flushPendingSearch);
  }

  function buildCandidatesQuery(): TeamCandidatesQuery {
    return {
      page_size: PAGE_SIZE,
      ...(query.q ? { q: query.q } : {}),
      scope: query.scopeUnassignedOnly ? 'unassigned' : 'all',
      archived: query.filterIncludeArchived ? 'all' : '0',
      ...(query.filterHasToken ? { has_access_token: 'true' } : {}),
      ...(query.filterHasPassword ? { has_password: 'true' } : {}),
      ...(query.filterTotpEnabled ? { totp_enabled: 'true' } : {}),
    };
  }

  async function fetchCandidates(): Promise<void> {
    pagination.startRead();
    const teamId = props.team?.id;
    if (!active.value || !teamId) return;
    invalidateRead();
    const controller = new AbortController();
    loadController = controller;
    loading.value = true;
    loadError.value = '';

    const requestQuery = buildCandidatesQuery();
    const isCurrent = () => loadController === controller && active.value && props.team?.id === teamId;
    try {
      const result = await pagination.readPage(
        page => props.api.listCandidates(teamId, { ...requestQuery, page }, controller.signal),
        isCurrent,
        { clearRows: () => { items.value = []; } },
      );
      if (!result || !isCurrent()) return;
      items.value = result.outOfRange ? [] : result.response.items;
      total.value = result.response.total;
      if (result.outOfRange) loadError.value = TEAM_PAGE_CHANGED_MESSAGE;
    } catch (error) {
      if (!isCurrent() || isAbortError(error)) return;
      loadError.value = error instanceof Error ? error.message : '加载候选账号失败';
    } finally {
      if (loadController === controller) {
        loadController = null;
        loading.value = false;
      }
    }
  }

  function applyFilters(): void {
    query.page = 1;
    pagination.scheduleRead();
  }

  function commitSearch(value: string): void {
    query.q = value;
    applyFilters();
  }

  function clearSearch(): void {
    search.resetSearchDraft();
    if (query.q) commitSearch('');
  }

  function goPage(nextPage: number): void {
    if (nextPage < 1 || nextPage > totalPages.value || loading.value) return;
    pagination.setPage(nextPage);
  }

  return {
    page, scopeUnassignedOnly, filterHasToken, filterHasPassword, filterTotpEnabled, filterIncludeArchived,
    total, loading, loadError, items, totalPages, fetchCandidates, applyFilters, clearSearch, goPage,
    abortCandidates, resetCandidates, resumeCandidates,
    searchDraft: search.searchDraft, setSearchDraft: search.setSearchDraft, submitSearch: search.submitSearch,
    compositionStart: search.compositionStart, compositionEnd: search.compositionEnd,
  };
}
