import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue';
import type { TeamsApi } from '../../api/teams';
import {
  readTeamWorkspacePage,
  type TeamWorkspaceFacets,
  type TeamWorkspaceQuery,
} from '../../api/teams/workspaceQueries';
import type { TeamDTO, TeamDecimalId } from './contracts';
import { isTeamActivelyRunning, teamRoleLabel, teamSyncLabel } from './statusLabels';
import { useTeamPolling } from './useTeamPolling';
import { TEAM_PAGE_CHANGED_MESSAGE, useTeamPagination } from './useTeamPagination';
import { useTeamSearch } from './useTeamSearch';
import { useTeamVisibility } from './useTeamVisibility';

interface TeamsListEvents {
  closeMenu(): void;
  closeFilters(): void;
  onResult(items: TeamDTO[]): void;
  onHidden(): void;
}

export function useTeamsList(props: { api: TeamsApi; visible: boolean }, events: TeamsListEvents) {
  const visible = useTeamVisibility(() => props.visible);
  const query = reactive<TeamWorkspaceQuery>({
    page: 1,
    pageSize: 20,
    filters: { q: '', role: '', lastSyncStatus: '' },
  });

  const loading = ref(false);
  const error = ref('');
  const items = ref<TeamDTO[]>([]);
  const total = ref(0);
  const facets = ref<TeamWorkspaceFacets>({});
  const selectedIds = ref<Set<TeamDecimalId>>(new Set());
  let activeController: AbortController | null = null;
  let requestSeq = 0;
  function invalidateRead(): void {
    requestSeq += 1;
    activeController?.abort();
    activeController = null;
  }
  const pagination = useTeamPagination(query, fetchList, invalidateRead);
  const pageSelected = computed(
    () => items.value.length > 0 && items.value.every((row) => selectedIds.value.has(row.id)),
  );
  const pageIndeterminate = computed(
    () => !pageSelected.value && items.value.some((row) => selectedIds.value.has(row.id)),
  );

  function toggleSelectAllPage(checked: boolean): void {
    const next = new Set(selectedIds.value);
    for (const row of items.value) {
      if (checked) next.add(row.id);
      else next.delete(row.id);
    }
    selectedIds.value = next;
  }

  function toggleSelectRow(teamId: TeamDecimalId, checked: boolean): void {
    const next = new Set(selectedIds.value);
    if (checked) next.add(teamId);
    else next.delete(teamId);
    selectedIds.value = next;
  }

  function clearSelection(): void {
    selectedIds.value = new Set();
  }

  const activeFilterChips = computed(() => {
    const chips: Array<{ key: string; label: string; removeLabel: string }> = [];
    if (query.filters.q) {
      chips.push({ key: 'q', label: `关键词：${query.filters.q}`, removeLabel: '清除关键词筛选' });
    }
    if (query.filters.role) {
      chips.push({
        key: 'role',
        label: `母号角色：${teamRoleLabel(query.filters.role)}`,
        removeLabel: '清除母号角色筛选',
      });
    }
    if (query.filters.lastSyncStatus) {
      chips.push({
        key: 'lastSyncStatus',
        label: `同步状态：${teamSyncLabel(query.filters.lastSyncStatus)}`,
        removeLabel: '清除同步状态筛选',
      });
    }
    return chips;
  });

  const isFiltered = computed(() => activeFilterChips.value.length > 0);

  function removeFilter(key: string): void {
    if (key === 'q') {
      clearSearch();
      return;
    } else if (key === 'role') {
      query.filters.role = '';
    } else if (key === 'lastSyncStatus') {
      query.filters.lastSyncStatus = '';
    }
    query.page = 1;
    pagination.scheduleRead();
  }

  function clearAllFilters(): void {
    resetSearchDraft();
    query.filters.q = '';
    query.filters.role = '';
    query.filters.lastSyncStatus = '';
    query.page = 1;
    pagination.scheduleRead();
  }

  function commitSearch(value: string): void {
    query.filters.q = value;
    query.page = 1;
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

  function applyRoleFilter(value: string): void {
    query.filters.role = value;
    query.page = 1;
    events.closeFilters();
    pagination.scheduleRead();
  }

  function applySyncStatusFilter(value: string): void {
    query.filters.lastSyncStatus = value;
    query.page = 1;
    events.closeFilters();
    pagination.scheduleRead();
  }

  function handlePageChange(nextPage: number): void {
    if (nextPage === query.page) return;
    events.closeMenu();
    pagination.setPage(nextPage);
  }

  function handleSizeChange(nextSize: number): void {
    if (nextSize === query.pageSize) return;
    events.closeMenu();
    pagination.setSize(nextSize);
  }

  async function fetchList(options: { silent?: boolean; includeFacets?: boolean } = {}): Promise<void> {
    if (!pagination.startRead(options.silent) || !visible.value) return;
    activeController?.abort();
    const controller = new AbortController();
    activeController = controller;
    const seq = ++requestSeq;

    if (!options.silent) {
      loading.value = true;
    }
    error.value = '';

    const requestQuery = { pageSize: query.pageSize, filters: { ...query.filters } };
    const includeFacets = options.includeFacets ?? true;

    const isCurrent = () => !controller.signal.aborted && seq === requestSeq;
    try {
      const result = await pagination.readPage(
        (page) =>
          readTeamWorkspacePage(props.api, { ...requestQuery, page }, includeFacets, controller.signal),
        isCurrent,
        {
          silent: options.silent,
          clearRows: () => {
            items.value = [];
            events.onResult(items.value);
          },
        },
      );
      if (!result || !isCurrent()) return;
      const res = result.response;
      items.value = result.outOfRange ? [] : res.items;
      if (result.outOfRange) error.value = TEAM_PAGE_CHANGED_MESSAGE;
      total.value = res.total;
      events.onResult(items.value);
      if (res.facets && Object.keys(res.facets).length > 0) {
        facets.value = res.facets;
      }
    } catch (err) {
      if (!isCurrent()) return;
      const message = err instanceof Error ? err.message : '加载 Team 工作区列表失败';
      if (!options.silent) {
        error.value = message;
      }
    } finally {
      if (activeController === controller) {
        activeController = null;
      }
      if (seq === requestSeq) {
        loading.value = false;
      }
    }
  }

  function removeDeleted(teamId: TeamDecimalId): void {
    selectedIds.value = new Set([...selectedIds.value].filter((id) => id !== teamId));
    items.value = items.value.filter((team) => team.id !== teamId);
    total.value = Math.max(0, total.value - 1);
  }

  useTeamPolling({
    visible: () => props.visible,
    shouldPoll: () => items.value.some(isTeamActivelyRunning),
    onPoll: () => fetchList({ silent: true, includeFacets: false }),
    onResume: false,
    intervalMs: 3000,
  });

  onMounted(() => {
    void fetchList();
  });

  watch(
    visible,
    (active) => {
      if (active) {
        pagination.scheduleRead(flushPendingSearch);
      } else {
        pagination.cancel();
        invalidateRead();
        loading.value = false;
        events.onHidden();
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
    pageSelected,
    pageIndeterminate,
    activeFilterChips,
    isFiltered,
    toggleSelectAllPage,
    toggleSelectRow,
    clearSelection,
    removeFilter,
    clearAllFilters,
    clearSearch,
    applyRoleFilter,
    applySyncStatusFilter,
    handlePageChange,
    handleSizeChange,
    fetchList,
    removeDeleted,
  };
}
