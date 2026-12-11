import { nextTick, ref, shallowRef, type Ref } from 'vue';
import type TeamDetailView from './TeamDetailView.vue';
import type TeamsListView from './TeamsListView.vue';
import type {
  AccountsJoinRequestPayload,
  JoinRequestDTO,
  TeamDTO,
  TeamDialogCloseOptions,
  TeamDecimalId,
  TeamsNavigationState,
} from './contracts';
import type { useTeamsNavigation } from './useTeamsNavigation';

interface TeamModalSessionsOptions {
  navigation: ReturnType<typeof useTeamsNavigation>;
  listRef: Ref<InstanceType<typeof TeamsListView> | null>;
  detailRef: Ref<InstanceType<typeof TeamDetailView> | null>;
}

export function useTeamModalSessions(options: TeamModalSessionsOptions) {
  const { listRef, detailRef } = options;
  const { view, activeTeamId, activeDetailTeam, joinRequestFilters, navigate } = options.navigation;

  // 弹窗状态
  const bindModalOpen = ref(false);
  const bindModalMode = ref<'bind' | 'change_manager'>('bind');
  const bindTargetTeam = shallowRef<TeamDTO | null>(null);

  const editModalOpen = ref(false);
  const editingTeam = shallowRef<TeamDTO | null>(null);

  const candidateModalOpen = ref(false);
  const candidateTeam = shallowRef<TeamDTO | null>(null);

  const joinModalOpen = ref(false);
  const joinInitialTeam = shallowRef<TeamDTO | null>(null);
  const joinTarget = shallowRef<AccountsJoinRequestPayload | null>(null);

  const externalInviteModalOpen = ref(false);
  const externalInviteTeam = shallowRef<TeamDTO | null>(null);

  function closeExternalInviteForNavigation(normalized: TeamsNavigationState): void {
    if (normalized.view !== 'detail' || normalized.team_id !== externalInviteTeam.value?.id) {
      externalInviteModalOpen.value = false;
    }
  }

  function openBindModal(): void {
    bindModalMode.value = 'bind';
    bindTargetTeam.value = null;
    bindModalOpen.value = true;
  }

  function handleOpenChangeManager(team: TeamDTO): void {
    bindModalMode.value = 'change_manager';
    bindTargetTeam.value = team;
    bindModalOpen.value = true;
  }

  function handleOpenEdit(team: TeamDTO): void {
    editingTeam.value = team;
    editModalOpen.value = true;
  }

  function handleOpenJoinFromTeam(team: TeamDTO): void {
    candidateTeam.value = team;
    candidateModalOpen.value = true;
  }

  function handleOpenExternalInvite(team: TeamDTO): void {
    externalInviteTeam.value = team;
    externalInviteModalOpen.value = true;
  }

  function openJoinFromAccounts(payload: AccountsJoinRequestPayload): void {
    joinInitialTeam.value =
      payload.targetTeamId && activeDetailTeam.value?.id === payload.targetTeamId
        ? activeDetailTeam.value
        : null;
    joinTarget.value = payload;
    joinModalOpen.value = true;
  }

  function handleConfirmCandidates(payload: {
    accountIds: TeamDecimalId[];
    expectedEmails: Record<string, string>;
  }): void {
    const target = candidateTeam.value;
    candidateModalOpen.value = false;
    if (!target) return;
    joinInitialTeam.value = target;
    joinTarget.value = {
      mode: 'explicit',
      accountIds: payload.accountIds,
      expectedEmails: payload.expectedEmails,
      targetTeamId: target.id,
    };
    joinModalOpen.value = true;
  }

  function handleTeamBound(team: TeamDTO): void {
    bindModalOpen.value = false;
    void listRef.value?.refresh({ silent: true });
    navigate({ view: 'detail', team_id: team.id, section: 'members' }, 'push');
  }

  function handleManagerUpdated(team: TeamDTO): void {
    bindModalOpen.value = false;
    handleTeamUpdated(team);
  }

  function handleOpenExistingTeam(teamId: TeamDecimalId): void {
    bindModalOpen.value = false;
    navigate({ view: 'detail', team_id: teamId, section: 'members' }, 'push');
  }

  function handleTeamUpdated(team: TeamDTO): void {
    editModalOpen.value = false;
    if (editingTeam.value?.id === team.id) {
      editingTeam.value = team;
    }
    if (activeDetailTeam.value?.id === team.id) {
      activeDetailTeam.value = team;
    }
    if (joinInitialTeam.value?.id === team.id) {
      joinInitialTeam.value = team;
    }
    if (candidateTeam.value?.id === team.id) {
      candidateTeam.value = team;
    }
    if (externalInviteTeam.value?.id === team.id) {
      externalInviteTeam.value = team;
    }
    if (view.value === 'detail' && activeTeamId.value === team.id) {
      detailRef.value?.updateTeamSnapshot(team);
    }
    void listRef.value?.refresh({ silent: true });
  }

  function handleEditConflict(): void {
    if (view.value === 'detail' && activeTeamId.value) {
      void detailRef.value?.refresh({ silent: true });
    }
    void listRef.value?.refresh({ silent: true });
  }

  function handleJoinSubmitted(receipt: JoinRequestDTO, teamId: TeamDecimalId): void {
    joinRequestFilters.value = { ...joinRequestFilters.value, [teamId]: receipt.id };
    if (view.value === 'detail' && activeTeamId.value === teamId) {
      detailRef.value?.refreshAll();
    }
    void listRef.value?.refresh({ silent: true });
  }

  function handleExternalInviteSubmitted(receipt: JoinRequestDTO, teamId: TeamDecimalId): void {
    if (view.value !== 'detail' || activeTeamId.value !== teamId) return;
    externalInviteModalOpen.value = false;
    joinRequestFilters.value = { ...joinRequestFilters.value, [teamId]: receipt.id };
    navigate({ view: 'detail', team_id: teamId, section: 'invitations' }, 'replace');
    void nextTick(() => detailRef.value?.refreshAll());
    void listRef.value?.refresh({ silent: true });
  }

  function closeDialogs(options: TeamDialogCloseOptions = {}): void {
    bindModalOpen.value = false;
    editModalOpen.value = false;
    if (!options.preserveCandidate) candidateModalOpen.value = false;
    joinModalOpen.value = false;
    externalInviteModalOpen.value = false;
  }

  return {
    bindModalOpen,
    bindModalMode,
    bindTargetTeam,
    editModalOpen,
    editingTeam,
    candidateModalOpen,
    candidateTeam,
    joinModalOpen,
    joinInitialTeam,
    joinTarget,
    externalInviteModalOpen,
    externalInviteTeam,
    closeExternalInviteForNavigation,
    openBindModal,
    handleOpenChangeManager,
    handleOpenEdit,
    handleOpenJoinFromTeam,
    handleOpenExternalInvite,
    openJoinFromAccounts,
    handleConfirmCandidates,
    handleTeamBound,
    handleManagerUpdated,
    handleOpenExistingTeam,
    handleTeamUpdated,
    handleEditConflict,
    handleJoinSubmitted,
    handleExternalInviteSubmitted,
    closeDialogs,
  };
}
