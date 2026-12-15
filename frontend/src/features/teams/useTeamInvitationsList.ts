import { onBeforeUnmount, reactive, ref, watch } from 'vue';
import type { TeamsApi } from '../../api/teams';
import {
  projectTeamInvitationFacets,
  readTeamInvitations,
  readTrackedTeamJoinRequest,
  type TeamInvitationFacets,
  type TeamInvitationFilters,
} from '../../api/teams/invitationRead';
import type { TeamDecimalId, TeamInvitationDTO } from './contracts';
import { TEAM_ACTIVE_EXECUTION_STATUSES } from './statusLabels';
import { useTeamPolling } from './useTeamPolling';
import { useTeamInvitationFilters } from './useTeamInvitationFilters';
import { useTeamInvitationSelection } from './useTeamInvitationSelection';
import { TEAM_PAGE_CHANGED_MESSAGE, useTeamPagination } from './useTeamPagination';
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
    const teamId = props.teamId,
      epoch = operationEpoch;
    return { teamId, current: () => epoch === operationEpoch && teamId === props.teamId };
  }

  const {
    activeFilterChips,
    isFiltered,
    searchDraft,
    setSearchDraft,
    resetSearchDraft,
    submitSearch,
    flushPendingSearch,
    compositionStart,
    compositionEnd,
    removeFilter,
    clearAllFilters,
    clearSearch,
    applyBusinessFilter,
    applyExecutionFilter,
    clearBusinessFilters,
    clearExecutionFilters,
  } = useTeamInvitationFilters(query, events, pagination.scheduleRead);

  const { setPage: handlePageChange, setSize: handleSizeChange } = pagination;

  async function fetchInvitations(
    options: { silent?: boolean; includeFacets?: boolean } = {},
  ): Promise<void> {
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
        (page) =>
          readTeamInvitations(props.api, teamId, { ...requestQuery, page }, readOptions, controller.signal),
        isCurrent,
        {
          silent: options.silent,
          clearRows: () => {
            items.value = [];
          },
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
          requestActive.value = ['preparing', ...TEAM_ACTIVE_EXECUTION_STATUSES].includes(
            receipt.request.status,
          );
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

  useTeamPolling({
    visible: () => props.visible,
    shouldPoll: () =>
      requestActive.value ||
      items.value.some((row) => TEAM_ACTIVE_EXECUTION_STATUSES.has(row.latest_execution.status)),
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

  watch(
    visible,
    (active) => {
      if (active) {
        pagination.scheduleRead(flushPendingSearch);
      } else {
        pagination.cancel();
        invalidateRead();
        loading.value = false;
      }
    },
    { flush: 'sync' },
  );

  onBeforeUnmount(() => {
    operationEpoch += 1;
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
    bulkBusy,
    error,
    items,
    total,
    facets,
    trackedRequestId,
    requestActive,
    actingIds,
    ...selection,
    activeFilterChips,
    isFiltered,
    operationScope,
    fetchInvitations,
    removeFilter,
    clearAllFilters,
    clearSearch,
    applyBusinessFilter,
    applyExecutionFilter,
    handlePageChange,
    handleSizeChange,
    clearBusinessFilters,
    clearExecutionFilters,
  };
}
