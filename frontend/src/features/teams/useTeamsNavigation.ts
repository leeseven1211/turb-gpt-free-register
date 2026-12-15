import { computed, nextTick, ref, shallowRef, type Ref } from 'vue';
import type TeamsListView from './TeamsListView.vue';
import {
  teamDecimalId,
  type TeamDTO,
  type TeamDecimalId,
  type TeamsHostCallbacks,
  type TeamsNavigationState,
} from './contracts';

interface TeamsNavigationOptions {
  initialNavigation?: Partial<TeamsNavigationState>;
  callbacks: () => TeamsHostCallbacks;
  listRef: Ref<InstanceType<typeof TeamsListView> | null>;
  closeExternalInviteForNavigation(next: TeamsNavigationState): void;
}

function normalizeState(next?: Partial<TeamsNavigationState>): TeamsNavigationState {
  if (next?.view === 'detail' && next.team_id) {
    return {
      tab: 'teams',
      view: 'detail',
      team_id: teamDecimalId(next.team_id, 'Team ID'),
      section: next.section === 'invitations' ? 'invitations' : 'members',
    };
  }
  return {
    tab: 'teams',
    view: 'list',
  };
}

export function useTeamsNavigation(context: TeamsNavigationOptions) {
  const { listRef } = context;
  const initialState = normalizeState(context.initialNavigation);
  const view = ref<'list' | 'detail'>(initialState.view);
  const activeTeamId = ref<TeamDecimalId | null>(initialState.team_id ?? null);
  const activeSection = ref<'members' | 'invitations'>(initialState.section ?? 'members');
  const joinRequestFilters = ref<Record<string, string>>({});
  const joinRequestFilterId = computed(() =>
    activeTeamId.value ? joinRequestFilters.value[activeTeamId.value] || '' : '',
  );
  const savedScrollY = ref(0);
  const activeDetailTeam = shallowRef<TeamDTO | null>(null);

  function clearJoinRequestFilter(teamId: TeamDecimalId | null = activeTeamId.value): void {
    if (!teamId) return;
    const next = { ...joinRequestFilters.value };
    delete next[teamId];
    joinRequestFilters.value = next;
  }

  function navigationState(): TeamsNavigationState {
    if (view.value === 'detail' && activeTeamId.value) {
      return {
        tab: 'teams',
        view: 'detail',
        team_id: activeTeamId.value,
        section: activeSection.value,
      };
    }
    return {
      tab: 'teams',
      view: 'list',
    };
  }

  function navigate(
    next: Partial<TeamsNavigationState>,
    mode: 'push' | 'replace' = 'push',
    options: { emit?: boolean } = {},
  ): void {
    const normalized = normalizeState(next);
    const wasList = view.value === 'list';
    context.closeExternalInviteForNavigation(normalized);

    if (normalized.view === 'detail' && normalized.team_id) {
      if (wasList && typeof window !== 'undefined') {
        savedScrollY.value = window.scrollY || 0;
      }
      view.value = 'detail';
      activeTeamId.value = normalized.team_id;
      activeSection.value = normalized.section ?? 'members';
      if (typeof window !== 'undefined' && wasList) {
        void nextTick(() => window.scrollTo({ top: 0 }));
      }
    } else {
      view.value = 'list';
      activeTeamId.value = null;
      activeSection.value = 'members';
      joinRequestFilters.value = {};
      activeDetailTeam.value = null;
      void nextTick(() => {
        if (typeof window !== 'undefined') {
          window.scrollTo({ top: savedScrollY.value });
        }
        if (wasList) void listRef.value?.refresh({ silent: true });
      });
    }

    if (options.emit !== false) {
      context.callbacks().onNavigation(navigationState(), mode);
    }
  }

  function handleOpenDetail(teamId: TeamDecimalId, section: 'members' | 'invitations' = 'members'): void {
    clearJoinRequestFilter(teamId);
    navigate({ view: 'detail', team_id: teamId, section }, 'push');
  }

  function handleBackToList(): void {
    navigate({ view: 'list' }, 'push');
  }

  function handleUpdateSection(section: 'members' | 'invitations'): void {
    if (activeSection.value === section) return;
    activeSection.value = section;
    context.callbacks().onNavigation(navigationState(), 'replace');
  }

  return {
    view,
    activeTeamId,
    activeSection,
    joinRequestFilters,
    joinRequestFilterId,
    activeDetailTeam,
    clearJoinRequestFilter,
    navigationState,
    navigate,
    handleOpenDetail,
    handleBackToList,
    handleUpdateSection,
  };
}
