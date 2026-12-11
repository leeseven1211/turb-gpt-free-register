import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue';
import type { TeamsApi } from '../../api/teams';
import type { TeamDecimalId, TeamFacets, TeamInvitationDTO, TeamInvitationsQuery } from './contracts';
import { TEAM_ACTIVE_EXECUTION_STATUSES } from './statusLabels';
import { useTeamPolling } from './useTeamPolling';
import { invitationFilterChips, type TeamInvitationFilters } from './teamInvitationFilters';
import { useTeamInvitationSelection } from './useTeamInvitationSelection';
import { TEAM_PAGE_CHANGED_MESSAGE, useTeamPagination } from './useTeamPagination';
import { useTeamSearch } from './useTeamSearch';
import { useTeamVisibility } from './useTeamVisibility';

export function useTeamInvitationsList(
  props: { api: TeamsApi; teamId: TeamDecimalId; visible: boolean; joinRequestId?: string },
  events: { clearJoinRequest(): void; refreshTeam(): void; closeFilters(): void },
) {
  const visible = useTeamVisibility(() => props.visible);
  const query = reactive<TeamInvitationFilters>({
    page: 1,
    page_size: 20,
    q: '',
    invitation_state: '',
    membership_state: '',
    execution_status: '',
    stage: '',
    join_request_id: props.joinRequestId || '',
  });

  const loading = ref(false);
  const bulkBusy = ref(false);
  const error = ref('');
  const items = ref<TeamInvitationDTO[]>([]);
  const total = ref(0);
  const facets = ref<TeamFacets>({});
  const trackedRequestId = ref(props.joinRequestId || '');
  const requestActive = ref(Boolean(props.joinRequestId));
  const actingIds = ref<Set<TeamDecimalId>>(new Set());

  const selection = useTeamInvitationSelection(items);
  const { clearSelection } = selection;
  const activeFilterChips = computed(() => invitationFilterChips(query));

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
    } else if (key === 'join_request_id') {
      query.join_request_id = '';
      events.clearJoinRequest();
    } else if (key === 'invitation_state') {
      query.invitation_state = '';
    } else if (key === 'membership_state') {
      query.membership_state = '';
    } else if (key === 'execution_status') {
      query.execution_status = '';
    } else if (key === 'stage') {
      query.stage = '';
    }
    query.page = 1;
    pagination.scheduleRead();
  }

  function clearAllFilters(): void {
    resetSearchDraft();
    query.q = '';
    query.invitation_state = '';
    query.membership_state = '';
    query.execution_status = '';
    query.stage = '';
    if (query.join_request_id) {
      query.join_request_id = '';
      events.clearJoinRequest();
    }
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

  function applyBusinessFilter(field: 'invitation_state' | 'membership_state', value: string): void {
    query[field] = value;
    query.page = 1;
    pagination.scheduleRead();
  }

  function applyExecutionFilter(field: 'execution_status' | 'stage', value: string): void {
    query[field] = value;
    query.page = 1;
    pagination.scheduleRead();
  }

  const { setPage: handlePageChange, setSize: handleSizeChange } = pagination;

  async function fetchInvitations(options: { silent?: boolean; includeFacets?: 0 | 1 } = {}): Promise<void> {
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

    const requestQuery: TeamInvitationsQuery = {
      page_size: query.page_size,
      include_facets: String(options.includeFacets ?? 1) as '0' | '1',
      ...(query.q ? { q: query.q } : {}),
      ...(query.invitation_state ? { invitation_state: query.invitation_state as NonNullable<TeamInvitationsQuery['invitation_state']> } : {}),
      ...(query.membership_state ? { membership_state: query.membership_state as NonNullable<TeamInvitationsQuery['membership_state']> } : {}),
      ...(query.execution_status ? { execution_status: query.execution_status as NonNullable<TeamInvitationsQuery['execution_status']> } : {}),
      ...(query.stage ? { stage: query.stage as NonNullable<TeamInvitationsQuery['stage']> } : {}),
      ...(query.join_request_id ? { join_request_id: query.join_request_id } : {}),
    };

    const isCurrent = () => !controller.signal.aborted && seq === requestSeq && props.teamId === teamId;
    try {
      const result = await pagination.readPage(
        page => props.api.listInvitations(teamId, { ...requestQuery, page }, controller.signal),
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
        const receipt = await props.api.getJoinRequest(teamId, receiptId, { page: 1, page_size: 1 }, controller.signal);
        if (!isCurrent()) return;
        if (trackedRequestId.value === receiptId) {
          requestActive.value = ['preparing', ...TEAM_ACTIVE_EXECUTION_STATUSES].includes(receipt.request.status);
        }
      }
      if (res.facets && Object.keys(res.facets).length > 0) {
        facets.value = res.facets;
      }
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
    query.invitation_state = '';
    query.membership_state = '';
    query.page = 1;
    events.closeFilters();
    pagination.scheduleRead();
  }

  function clearExecutionFilters(): void {
    query.execution_status = '';
    query.stage = '';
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
      const pending = fetchInvitations({ silent: true, includeFacets: 0 });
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
      if (!teamChanged && normalized === query.join_request_id) return;
      if (teamChanged) {
        operationEpoch += 1;
        actingIds.value = new Set();
        bulkBusy.value = false;
        resetSearchDraft(query.q);
        clearSelection();
        items.value = [];
        total.value = 0;
        facets.value = {};
      }
      query.join_request_id = normalized;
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
