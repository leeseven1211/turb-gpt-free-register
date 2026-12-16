import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue';
import type { TeamsApi } from '../../api/teams';
import {
  projectTeamMemberFacets,
  readTeamMembers,
  type TeamMembersPageQuery,
} from '../../api/teams/memberRead';
import type { TeamDecimalId, TeamFacets, TeamMemberDTO } from './contracts';
import { teamMemberFilterChips } from './teamMemberFilters';
import { useTeamMemberSelection } from './useTeamMemberSelection';
import { TEAM_PAGE_CHANGED_MESSAGE, useTeamPagination } from './useTeamPagination';
import { useTeamSearch } from './useTeamSearch';
import { useTeamVisibility } from './useTeamVisibility';

export function useTeamMembersList(
  props: { api: TeamsApi; teamId: TeamDecimalId; visible: boolean },
  events: { closeFilters(): void; closeRoleModal(): void; resetRoleTargets(): void },
) {
  const visible = useTeamVisibility(() => props.visible);
  const query = reactive<TeamMembersPageQuery>({
    page: 1,
    pageSize: 20,
    filters: { q: '', role: '', membershipState: 'joined', linked: 'all' },
  });

  const loading = ref(false);
  const error = ref('');
  const items = ref<TeamMemberDTO[]>([]);
  const total = ref(0);
  const facets = ref<TeamFacets>({});
  const {
    selectedIds,
    selectedMembers,
    selectableMembers,
    pageSelected,
    pageIndeterminate,
    clearSelection,
    toggleSelectAllPage,
    toggleSelectRow,
    retainSelectableMembers,
  } = useTeamMemberSelection(items);

  let activeController: AbortController | null = null;
  let requestSeq = 0;
  function invalidateRead(): void {
    requestSeq += 1;
    activeController?.abort();
    activeController = null;
  }
  const pagination = useTeamPagination(query, fetchMembers, invalidateRead);

  const activeFilterChips = computed(() => teamMemberFilterChips(query.filters));
  const isFiltered = computed(() => activeFilterChips.value.length > 0);

  function removeFilter(key: string): void {
    if (key === 'q') {
      clearSearch();
      return;
    } else if (key === 'linked') {
      query.filters.linked = 'all';
    } else if (key === 'role') {
      query.filters.role = '';
    } else if (key === 'membershipState') {
      query.filters.membershipState = 'joined';
    }
    query.page = 1;
    pagination.scheduleRead();
  }

  function clearAllFilters(): void {
    resetSearchDraft();
    query.filters.q = '';
    query.filters.role = '';
    query.filters.membershipState = 'joined';
    query.filters.linked = 'all';
    query.page = 1;
    pagination.scheduleRead();
  }

  function applyLinked(value: 'all' | 'linked' | 'unlinked'): void {
    query.filters.linked = value;
    query.page = 1;
    events.closeFilters();
    pagination.scheduleRead();
  }

  function applyRole(value: string): void {
    query.filters.role = value;
    query.page = 1;
    events.closeFilters();
    pagination.scheduleRead();
  }

  function applyMembershipState(value: string): void {
    query.filters.membershipState = value;
    query.page = 1;
    events.closeFilters();
    pagination.scheduleRead();
  }

  function commitSearch(value: string): void {
    query.filters.q = value;
    query.page = 1;
    events.closeRoleModal();
    pagination.scheduleRead();
  }

  const {
    searchDraft,
    setSearchDraft,
    resetSearchDraft,
    submitSearch,
    flushPendingSearch,
    compositionStart,
    compositionEnd,
  } = useTeamSearch(() => query.filters.q, commitSearch);

  function clearSearch(): void {
    resetSearchDraft();
    if (query.filters.q) commitSearch('');
  }

  const { setPage: handlePageChange, setSize: handleSizeChange } = pagination;

  async function fetchMembers(options: { silent?: boolean; includeFacets?: boolean } = {}): Promise<boolean> {
    if ((options.silent && loading.value) || !pagination.startRead(options.silent) || !visible.value)
      return false;
    const teamId = props.teamId;
    if (!teamId) return false;
    activeController?.abort();
    const controller = new AbortController();
    activeController = controller;
    const seq = ++requestSeq;

    if (!options.silent) {
      clearSelection();
      loading.value = true;
    }
    error.value = '';

    const request = { pageSize: query.pageSize, filters: { ...query.filters } };
    const readOptions = { includeFacets: options.includeFacets, signal: controller.signal };

    const isCurrent = () => !controller.signal.aborted && seq === requestSeq && props.teamId === teamId;
    try {
      const result = await pagination.readPage(
        (page) => readTeamMembers(props.api, teamId, { ...request, page }, readOptions),
        isCurrent,
        {
          silent: options.silent,
          clearRows: () => {
            items.value = [];
          },
        },
      );
      if (!result || !isCurrent()) return false;
      const res = result.response;
      items.value = result.outOfRange ? [] : res.items;
      if (result.outOfRange) error.value = TEAM_PAGE_CHANGED_MESSAGE;
      retainSelectableMembers();
      total.value = res.total;
      if (res.facets && Object.keys(res.facets).length > 0) {
        facets.value = projectTeamMemberFacets(res.facets);
      }
      return !result.outOfRange;
    } catch (err) {
      if (!isCurrent()) return false;
      const message = err instanceof Error ? err.message : '加载工作区成员失败';
      if (!options.silent) {
        error.value = message;
      }
      return false;
    } finally {
      if (activeController === controller) {
        activeController = null;
      }
      if (seq === requestSeq) {
        loading.value = false;
      }
    }
  }

  watch(
    () => props.teamId,
    (_teamId, previousId) => {
      resetSearchDraft(query.filters.q);
      query.page = 1;
      events.closeRoleModal();
      events.resetRoleTargets();
      clearSelection();
      items.value = [];
      total.value = 0;
      facets.value = {};
      if (previousId === undefined) void fetchMembers();
      else pagination.scheduleRead();
    },
    { immediate: true },
  );

  watch(
    visible,
    (active) => {
      if (active) {
        pagination.scheduleRead(flushPendingSearch);
      } else {
        pagination.cancel();
        invalidateRead();
        loading.value = false;
        events.closeRoleModal();
      }
    },
    { flush: 'sync' },
  );

  onBeforeUnmount(() => {
    invalidateRead();
  });

  return {
    setSearchDraft,
    submitSearch,
    compositionStart,
    compositionEnd,
    query,
    searchDraft,
    loading,
    error,
    items,
    total,
    facets,
    selectedIds,
    selectedMembers,
    selectableMembers,
    pageSelected,
    pageIndeterminate,
    activeFilterChips,
    isFiltered,
    clearSelection,
    toggleSelectAllPage,
    toggleSelectRow,
    removeFilter,
    clearAllFilters,
    applyLinked,
    applyRole,
    applyMembershipState,
    clearSearch,
    handlePageChange,
    handleSizeChange,
    fetchMembers,
  };
}
