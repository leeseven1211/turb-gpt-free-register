import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue';
import type { TeamsApi } from '../../api/teams';
import type { TeamDTO, TeamDecimalId, TeamFacets, TeamListQuery } from './contracts';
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
  const query = reactive<{
    page: number;
    page_size: number;
    q: string;
    role: string;
    last_sync_status: string;
  }>({
    page: 1,
    page_size: 20,
    q: '',
    role: '',
    last_sync_status: '',
  });

  const loading = ref(false);
  const error = ref('');
  const items = ref<TeamDTO[]>([]);
  const total = ref(0);
  const facets = ref<TeamFacets>({});
  const selectedIds = ref<Set<TeamDecimalId>>(new Set());
  let activeController: AbortController | null = null;
  let requestSeq = 0;
  function invalidateRead(): void {
    requestSeq += 1;
    activeController?.abort();
    activeController = null;
  }
  const pagination = useTeamPagination(query, fetchList, invalidateRead);
  const pageSelected = computed(() => items.value.length > 0 && items.value.every(row => selectedIds.value.has(row.id)));
  const pageIndeterminate = computed(() => !pageSelected.value && items.value.some(row => selectedIds.value.has(row.id)));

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
    if (query.q) {
      chips.push({ key: 'q', label: `关键词：${query.q}`, removeLabel: '清除关键词筛选' });
    }
    if (query.role) {
      chips.push({ key: 'role', label: `母号角色：${teamRoleLabel(query.role)}`, removeLabel: '清除母号角色筛选' });
    }
    if (query.last_sync_status) {
      chips.push({
        key: 'last_sync_status',
        label: `同步状态：${teamSyncLabel(query.last_sync_status)}`,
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
      query.role = '';
    } else if (key === 'last_sync_status') {
      query.last_sync_status = '';
    }
    query.page = 1;
    pagination.scheduleRead();
  }

  function clearAllFilters(): void {
    resetSearchDraft();
    query.q = '';
    query.role = '';
    query.last_sync_status = '';
    query.page = 1;
    pagination.scheduleRead();
  }

  function commitSearch(value: string): void {
    query.q = value;
    query.page = 1;
    pagination.scheduleRead();
  }

  const {
    searchDraft, setSearchDraft, resetSearchDraft, submitSearch, flushPendingSearch, compositionStart, compositionEnd,
  } = useTeamSearch(() => query.q, commitSearch);

  function clearSearch(): void {
    resetSearchDraft();
    if (query.q) commitSearch('');
  }

  function applyRoleFilter(value: string): void {
    query.role = value;
    query.page = 1;
    events.closeFilters();
    pagination.scheduleRead();
  }

  function applySyncStatusFilter(value: string): void {
    query.last_sync_status = value;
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
    if (nextSize === query.page_size) return;
    events.closeMenu();
    pagination.setSize(nextSize);
  }

  async function fetchList(options: { silent?: boolean; includeFacets?: 0 | 1 } = {}): Promise<void> {
    if (!pagination.startRead(options.silent) || !visible.value) return;
    activeController?.abort();
    const controller = new AbortController();
    activeController = controller;
    const seq = ++requestSeq;

    if (!options.silent) {
      loading.value = true;
    }
    error.value = '';

    const requestQuery: TeamListQuery = {
      page_size: query.page_size,
      include_facets: String(options.includeFacets ?? 1) as '0' | '1',
      ...(query.q ? { q: query.q } : {}),
      ...(query.role ? { role: query.role as NonNullable<TeamListQuery['role']> } : {}),
      ...(query.last_sync_status ? { last_sync_status: query.last_sync_status as NonNullable<TeamListQuery['last_sync_status']> } : {}),
    };

    const isCurrent = () => !controller.signal.aborted && seq === requestSeq;
    try {
      const result = await pagination.readPage(
        page => props.api.list({ ...requestQuery, page }, controller.signal),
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
    selectedIds.value = new Set([...selectedIds.value].filter(id => id !== teamId));
    items.value = items.value.filter(team => team.id !== teamId);
    total.value = Math.max(0, total.value - 1);
  }

  useTeamPolling({
    visible: () => props.visible,
    shouldPoll: () => items.value.some(isTeamActivelyRunning),
    onPoll: () => fetchList({ silent: true, includeFacets: 0 }),
    onResume: false,
    intervalMs: 3000,
  });

  onMounted(() => { void fetchList(); });

  watch(visible, active => {
    if (active) {
      pagination.scheduleRead(flushPendingSearch);
    } else {
      pagination.cancel();
      invalidateRead();
      loading.value = false;
      events.onHidden();
    }
  }, { flush: 'sync' });

  onBeforeUnmount(() => {
    invalidateRead();
  });

  return {
    setSearchDraft, submitSearch, compositionStart, compositionEnd,
    query, searchDraft, loading, error, items, total, facets, selectedIds, pageSelected, pageIndeterminate,
    activeFilterChips, isFiltered, toggleSelectAllPage, toggleSelectRow, clearSelection, removeFilter,
    clearAllFilters, clearSearch, applyRoleFilter, applySyncStatusFilter, handlePageChange, handleSizeChange,
    fetchList, removeDeleted,
  };
}
