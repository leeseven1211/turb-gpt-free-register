import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue';
import type { TeamsApi } from '../../api/teams';
import {
  projectTeamInvitationFacets, readTeamInvitations, readTrackedTeamJoinRequest,
  type TeamInvitationFacets, type TeamInvitationFilters,
} from '../../api/teams/invitationRead';
import type { TeamDecimalId, TeamInvitationDTO } from './contracts';
import { TEAM_ACTIVE_EXECUTION_STATUSES } from './statusLabels';
import { useTeamPolling } from './useTeamPolling';
import { invitationFilterChips } from './teamInvitationFilters';
import { useTeamInvitationSelection } from './useTeamInvitationSelection';
import { TEAM_PAGE_CHANGED_MESSAGE, useTeamPagination } from './useTeamPagination';
import { useTeamSearch } from './useTeamSearch';
import { useTeamVisibility } from './useTeamVisibility';

export function useTeamInvitationsList(
  props: { api: TeamsApi; teamId: TeamDecimalId; visible: boolean; joinRequestId?: string },
  events: { clearJoinRequest(): void; refreshTeam(): void; closeFilters(): void },
) {
  const visible = useTeamVisibility(() => props.visible);
  const query = reactive({
    page: 1,
    pageSize: 20,
    filters: {
      q: '',
      invitationState: '',
      membershipState: '',
      executionStatus: '',
      stage: '',
      joinRequestId: props.joinRequestId || '',
    } satisfies TeamInvitationFilters,
  });

  const loading = ref(false);
  const bulkBusy = ref(false);
  const error = ref('');
  const items = ref<TeamInvitationDTO[]>([]);
  const total = ref(0);
  const facets = ref<TeamInvitationFacets>({});
  const trackedRequestId = ref(props.joinRequestId || '');
  const requestActive = ref(Boolean(props.joinRequestId));
  const actingIds = ref<Set<TeamDecimalId>>(new Set());

  const selection = useTeamInvitationSelection(items);
  const { clearSelection } = selection;
  const activeFilterChips = computed(() => invitationFilterChips(query.filters));

  let activeController: AbortController | null = null;
  let requestSeq = 0;
  function invalidateRead(): void {
    requestSeq += 1;
    activeController?.abort();
    activeController = null;
  }
  const pagination = useTeamPagination(query, fetchInvitations, invalidateRead);
  let operationEpoch = 0;

  function operationScope() {
    const teamId = props.teamId, epoch = operationEpoch;
    return { teamId, current: () => epoch === operationEpoch && teamId === props.teamId };
  }

  const isFiltered = computed(() => activeFilterChips.value.length > 0);

  function removeFilter(key: string): void {
    if (key === 'q') {
      clearSearch();
      return;
    } else if (key === 'joinRequestId') {
      query.filters.joinRequestId = '';
      events.clearJoinRequest();
    } else if (key === 'invitationState') {
      query.filters.invitationState = '';
    } else if (key === 'membershipState') {
      query.filters.membershipState = '';
    } else if (key === 'executionStatus') {
      query.filters.executionStatus = '';
    } else if (key === 'stage') {
      query.filters.stage = '';
    }
    query.page = 1;
    pagination.scheduleRead();
  }

  function clearAllFilters(): void {
    resetSearchDraft();
    query.filters.q = '';
    query.filters.invitationState = '';
    query.filters.membershipState = '';
    query.filters.executionStatus = '';
    query.filters.stage = '';
    if (query.filters.joinRequestId) {
      query.filters.joinRequestId = '';
      events.clearJoinRequest();
    }
    query.page = 1;
    pagination.scheduleRead();
  }

  function commitSearch(value: string): void {
    query.filters.q = value;
    query.page = 1;
    pagination.scheduleRead();
  }

  const {
    searchDraft, setSearchDraft, resetSearchDraft, submitSearch, flushPendingSearch, compositionStart, compositionEnd,
  } = useTeamSearch(() => query.filters.q, commitSearch);

  function clearSearch(): void {
    resetSearchDraft();
    if (query.filters.q) commitSearch('');
  }

  function applyBusinessFilter(field: 'invitationState' | 'membershipState', value: string): void {
    query.filters[field] = value;
    query.page = 1;
    pagination.scheduleRead();
  }

  function applyExecutionFilter(field: 'executionStatus' | 'stage', value: string): void {
    query.filters[field] = value;
    query.page = 1;
    pagination.scheduleRead();
  }

  const { setPage: handlePageChange, setSize: handleSizeChange } = pagination;

  async function fetchInvitations(options: { silent?: boolean; includeFacets?: boolean } = {}): Promise<void> {
    if (!pagination.startRead(options.silent) || !visible.value) return;
    if (!props.teamId) return;
    activeController?.abort();
    const controller = new AbortController();
    activeController = controller;
    const seq = ++requestSeq;
    const teamId = props.teamId;

    if (!options.silent) {
      loading.value = true;
    }
    error.value = '';

    const requestQuery = { pageSize: query.pageSize, filters: { ...query.filters } };
    const readOptions = { includeFacets: options.includeFacets };

    const isCurrent = () => !controller.signal.aborted && seq === requestSeq && props.teamId === teamId;
    try {
      const result = await pagination.readPage(
        page => readTeamInvitations(props.api, teamId, { ...requestQuery, page }, readOptions, controller.signal),
        isCurrent,
        {
          silent: options.silent,
          clearRows: () => { items.value = []; },
        },
      );
      if (!result || !isCurrent()) return;
      const res = result.response;
      items.value = result.outOfRange ? [] : res.items;
      if (result.outOfRange) error.value = TEAM_PAGE_CHANGED_MESSAGE;
      total.value = res.total;
      const receiptId = trackedRequestId.value;
      if (receiptId && !result.outOfRange) {
        const receipt = await readTrackedTeamJoinRequest(props.api, teamId, receiptId, controller.signal);
        if (!isCurrent()) return;
        if (trackedRequestId.value === receiptId) {
          requestActive.value = ['preparing', ...TEAM_ACTIVE_EXECUTION_STATUSES].includes(receipt.request.status);
        }
      }
      const nextFacets = projectTeamInvitationFacets(res.facets);
      if (nextFacets) facets.value = nextFacets;
    } catch (err) {
      if (!isCurrent()) return;
      const message = err instanceof Error ? err.message : '加载邀请与入组记录失败';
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

  function clearBusinessFilters(): void {
    query.filters.invitationState = '';
    query.filters.membershipState = '';
    query.page = 1;
    events.closeFilters();
    pagination.scheduleRead();
  }

  function clearExecutionFilters(): void {
    query.filters.executionStatus = '';
    query.filters.stage = '';
    query.page = 1;
    events.closeFilters();
    pagination.scheduleRead();
  }

  useTeamPolling({
    visible: () => props.visible,
    shouldPoll: () => requestActive.value || items.value.some(row => TEAM_ACTIVE_EXECUTION_STATUSES.has(row.latest_execution.status)),
    onPoll: async () => {
      const teamId = props.teamId;
      const priorSeq = requestSeq;
      const pending = fetchInvitations({ silent: true, includeFacets: false });
      const seq = requestSeq;
      await pending;
      if (seq !== priorSeq && visible.value && props.teamId === teamId && seq === requestSeq) {
        events.refreshTeam();
      }
    },
    onResume: false,
    intervalMs: 3000,
  });

  watch(
    [() => props.teamId, () => props.joinRequestId],
    ([teamId, nextId], [previousTeamId]) => {
      const normalized = nextId || '';
      const teamChanged = teamId !== previousTeamId;
      if (!teamChanged && normalized === query.filters.joinRequestId) return;
      if (teamChanged) {
        operationEpoch += 1;
        actingIds.value = new Set();
        bulkBusy.value = false;
        resetSearchDraft(query.filters.q);
        clearSelection();
        items.value = [];
        total.value = 0;
        facets.value = {};
      }
      query.filters.joinRequestId = normalized;
      trackedRequestId.value = normalized;
      requestActive.value = Boolean(normalized);
      query.page = 1;
      if (previousTeamId === undefined) void fetchInvitations();
      else pagination.scheduleRead();
    },
    { immediate: true },
  );

  watch(visible, active => {
    if (active) {
      pagination.scheduleRead(flushPendingSearch);
    } else {
      pagination.cancel();
      invalidateRead();
      loading.value = false;
    }
  }, { flush: 'sync' });

  onBeforeUnmount(() => {
    operationEpoch += 1;
    invalidateRead();
  });

  return {
    setSearchDraft, submitSearch, compositionStart, compositionEnd,
    query, searchDraft, loading, bulkBusy, error, items, total, facets, trackedRequestId, requestActive, actingIds,
    ...selection, activeFilterChips, isFiltered, operationScope, fetchInvitations, removeFilter, clearAllFilters,
    clearSearch, applyBusinessFilter, applyExecutionFilter, handlePageChange, handleSizeChange,
    clearBusinessFilters, clearExecutionFilters,
  };
}
