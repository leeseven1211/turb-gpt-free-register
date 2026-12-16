import { computed } from 'vue';
import type { TeamInvitationFilters } from '../../api/teams/invitationRead';
import { invitationFilterChips } from './teamInvitationFilters';
import { useTeamSearch } from './useTeamSearch';

export function useTeamInvitationFilters(
  query: { page: number; filters: TeamInvitationFilters },
  events: { clearJoinRequest(): void; closeFilters(): void },
  scheduleRead: () => void,
) {
  const activeFilterChips = computed(() => invitationFilterChips(query.filters));
  const isFiltered = computed(() => activeFilterChips.value.length > 0);

  function commitSearch(value: string): void {
    query.filters.q = value;
    query.page = 1;
    scheduleRead();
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
    scheduleRead();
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
    scheduleRead();
  }

  function applyBusinessFilter(field: 'invitationState' | 'membershipState', value: string): void {
    query.filters[field] = value;
    query.page = 1;
    scheduleRead();
  }

  function applyExecutionFilter(field: 'executionStatus' | 'stage', value: string): void {
    query.filters[field] = value;
    query.page = 1;
    scheduleRead();
  }

  function clearBusinessFilters(): void {
    query.filters.invitationState = '';
    query.filters.membershipState = '';
    query.page = 1;
    events.closeFilters();
    scheduleRead();
  }

  function clearExecutionFilters(): void {
    query.filters.executionStatus = '';
    query.filters.stage = '';
    query.page = 1;
    events.closeFilters();
    scheduleRead();
  }

  return {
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
  };
}
