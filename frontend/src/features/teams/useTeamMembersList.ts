import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue';
import type { TeamsApi } from '../../api/teams';
import { canChangeTeamMemberRole, type TeamDecimalId, type TeamFacets, type TeamMemberDTO, type TeamMembersQuery } from './contracts';
import { teamMembershipLabel, teamRoleLabel } from './statusLabels';
import { LINKED_OPTIONS, MEMBERSHIP_STATE_OPTIONS, type TeamMemberFilters } from './teamMemberFilters';
import { useTeamPagination } from './useTeamPagination';

export function useTeamMembersList(
  props: { api: TeamsApi; teamId: TeamDecimalId; visible: boolean },
  events: { closeFilters(): void; closeRoleModal(): void; resetRoleTargets(): void },
) {
  const query = reactive<TeamMemberFilters>({
    page: 1,
    page_size: 20,
    q: '',
    role: '',
    membership_state: 'joined',
    linked: 'all',
  });

  const searchDraft = ref('');
  const loading = ref(false);
  const error = ref('');
  const items = ref<TeamMemberDTO[]>([]);
  const total = ref(0);
  const facets = ref<TeamFacets>({});
  const selectedIds = ref<Set<TeamDecimalId>>(new Set());
  const selectedMembers = computed(() => items.value.filter(member => selectedIds.value.has(member.id)));
  const selectableMembers = computed(() => items.value.filter(canChangeTeamMemberRole));
  const pageSelected = computed(() => selectableMembers.value.length > 0 &&
    selectableMembers.value.every(member => selectedIds.value.has(member.id)));
  const pageIndeterminate = computed(() => !pageSelected.value && selectedMembers.value.length > 0);

  function clearSelection(): void {
    selectedIds.value = new Set();
  }

  function toggleSelectAllPage(checked: boolean): void {
    selectedIds.value = new Set(checked ? selectableMembers.value.map(member => member.id) : []);
  }

  function toggleSelectRow(member: TeamMemberDTO, checked: boolean): void {
    if (!canChangeTeamMemberRole(member)) return;
    const next = new Set(selectedIds.value);
    if (checked) next.add(member.id);
    else next.delete(member.id);
    selectedIds.value = next;
  }

  let searchTimer: ReturnType<typeof setTimeout> | undefined;
  let activeController: AbortController | null = null;
  let requestSeq = 0;
  const pagination = useTeamPagination(query, fetchMembers, () => {
    requestSeq += 1;
    activeController?.abort();
    activeController = null;
  });

  const activeFilterChips = computed(() => {
    const chips: Array<{ key: string; label: string; removeLabel: string }> = [];
    if (query.q) {
      chips.push({ key: 'q', label: `关键词：${query.q}`, removeLabel: '清除关键词筛选' });
    }
    if (query.linked !== 'all') {
      const label = LINKED_OPTIONS.find(o => o.value === query.linked)?.label ?? query.linked;
      chips.push({ key: 'linked', label: `本地账号：${label}`, removeLabel: '清除本地账号筛选' });
    }
    if (query.role) {
      chips.push({ key: 'role', label: `角色：${teamRoleLabel(query.role)}`, removeLabel: '清除角色筛选' });
    }
    if (query.membership_state !== 'joined') {
      const label = MEMBERSHIP_STATE_OPTIONS.find(o => o.value === query.membership_state)?.label ?? teamMembershipLabel(query.membership_state);
      chips.push({ key: 'membership_state', label: `成员状态：${label}`, removeLabel: '恢复默认仅查看已加入' });
    }
    return chips;
  });

  const isFiltered = computed(() => activeFilterChips.value.length > 0);

  function removeFilter(key: string): void {
    if (key === 'q') {
      clearTimeout(searchTimer);
      searchDraft.value = '';
      query.q = '';
    } else if (key === 'linked') {
      query.linked = 'all';
    } else if (key === 'role') {
      query.role = '';
    } else if (key === 'membership_state') {
      query.membership_state = 'joined';
    }
    query.page = 1;
    void fetchMembers();
  }

  function clearAllFilters(): void {
    clearTimeout(searchTimer);
    searchDraft.value = '';
    query.q = '';
    query.role = '';
    query.membership_state = 'joined';
    query.linked = 'all';
    query.page = 1;
    void fetchMembers();
  }

  function applyLinked(value: 'all' | 'linked' | 'unlinked'): void {
    query.linked = value;
    query.page = 1;
    events.closeFilters();
    void fetchMembers();
  }

  function applyRole(value: string): void {
    query.role = value;
    query.page = 1;
    events.closeFilters();
    void fetchMembers();
  }

  function applyMembershipState(value: string): void {
    query.membership_state = value;
    query.page = 1;
    events.closeFilters();
    void fetchMembers();
  }

  function clearSearch(): void {
    clearTimeout(searchTimer);
    searchDraft.value = '';
    if (query.q !== '') {
      query.q = '';
      query.page = 1;
      void fetchMembers();
    }
  }

  const { setPage: handlePageChange, setSize: handleSizeChange } = pagination;

  async function fetchMembers(options: { silent?: boolean; includeFacets?: 0 | 1 } = {}): Promise<boolean> {
    pagination.cancel();
    if (!props.visible) return false;
    if (!props.teamId) return false;
    activeController?.abort();
    const controller = new AbortController();
    activeController = controller;
    const seq = ++requestSeq;

    if (!options.silent) {
      clearSelection();
      loading.value = true;
    }
    error.value = '';

    const requestQuery: TeamMembersQuery = {
      page: query.page,
      page_size: query.page_size,
      include_facets: String(options.includeFacets ?? 1) as '0' | '1',
      ...(query.q ? { q: query.q } : {}),
      ...(query.role ? { role: query.role as NonNullable<TeamMembersQuery['role']> } : {}),
      membership_state: (query.membership_state || 'joined') as NonNullable<TeamMembersQuery['membership_state']>,
      linked: query.linked,
    };

    try {
      const res = await props.api.listMembers(props.teamId, requestQuery, controller.signal);
      if (seq !== requestSeq) return false;
      items.value = res.items;
      selectedIds.value = new Set(res.items.filter(member => canChangeTeamMemberRole(member) &&
        selectedIds.value.has(member.id)).map(member => member.id));
      total.value = res.total;
      if (res.facets && Object.keys(res.facets).length > 0) {
        facets.value = res.facets;
      }
      return true;
    } catch (err) {
      if (controller.signal.aborted || seq !== requestSeq) return false;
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

  watch(searchDraft, value => {
    clearTimeout(searchTimer);
    const trimmed = value.trim();
    if (trimmed === query.q) return;
    searchTimer = setTimeout(() => {
      query.q = trimmed;
      query.page = 1;
      events.closeRoleModal();
      clearSelection();
      void fetchMembers();
    }, 250);
  });

  watch(
    () => props.teamId,
    () => {
      query.page = 1;
      events.closeRoleModal();
      events.resetRoleTargets();
      clearSelection();
      items.value = [];
      total.value = 0;
      facets.value = {};
      void fetchMembers();
    },
    { immediate: true },
  );

  watch(() => props.visible, active => {
    if (active) {
      void fetchMembers();
    } else {
      activeController?.abort();
      activeController = null;
      requestSeq += 1;
      loading.value = false;
      events.closeRoleModal();
    }
  });

  onBeforeUnmount(() => {
    clearTimeout(searchTimer);
    activeController?.abort();
  });

  function submitSearch(): void {
    query.q = searchDraft.value.trim();
    query.page = 1;
    void fetchMembers();
  }
  return {
    query, searchDraft, loading, error, items, total, facets, selectedIds, selectedMembers, selectableMembers,
    pageSelected, pageIndeterminate, activeFilterChips, isFiltered, clearSelection, toggleSelectAllPage, toggleSelectRow,
    removeFilter, clearAllFilters, applyLinked, applyRole, applyMembershipState, clearSearch,
    handlePageChange, handleSizeChange, fetchMembers, submitSearch,
  };
}
