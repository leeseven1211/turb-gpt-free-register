import { ref } from 'vue';
import { teamsApi } from '../../api/teams';
import { useAbortableRequest } from '../../shared/useAbortableRequest';
import type { AccountActionContext } from './useAccounts';

export interface AccountTeamBridge {
  openJoinFromAccounts?: (payload: unknown) => Promise<void> | void;
  navigate?: (nav: unknown) => void;
}

export function useAccountTeamCandidate(deps: {
  getActionContext: () => AccountActionContext;
  getTotal: () => number;
  isAccountsVisible: () => boolean;
  notify: (message: string) => void;
  teamBridge?: AccountTeamBridge;
}) {
  const targetTeam = ref<{ team_id: string; effective_name: string } | null>(null);
  const submittingTeamSelection = ref(false);
  const teamSelectionRequest = useAbortableRequest();

  function invalidateTeamSelection() {
    teamSelectionRequest.cancel();
    submittingTeamSelection.value = false;
  }

  function clearTeamCandidateMode() {
    invalidateTeamSelection();
    targetTeam.value = null;
  }

  function enterTeamCandidateMode(team: { team_id: string; effective_name: string }) {
    invalidateTeamSelection();
    targetTeam.value = { team_id: String(team.team_id), effective_name: String(team.effective_name || '') };
  }

  async function submitSelectedToTargetTeam() {
    if (!targetTeam.value || submittingTeamSelection.value) return;
    const context = deps.getActionContext();
    if (!context.accountIds.length) {
      deps.notify('请先选择账号');
      return;
    }
    const teamId = targetTeam.value.team_id;
    const teamsPage = deps.teamBridge;
    if (!teamsPage?.openJoinFromAccounts) {
      deps.notify('Team 管理模块尚未就绪，请稍后重试');
      return;
    }
    clearTeamCandidateMode();
    await teamsPage.openJoinFromAccounts({
      mode: 'explicit',
      accountIds: [...context.accountIds],
      expectedEmails: { ...context.expectedEmails },
      targetTeamId: teamId,
    });
  }

  async function submitFilteredToTargetTeam() {
    if (
      !deps.isAccountsVisible() ||
      !targetTeam.value ||
      deps.getTotal() < 1 ||
      submittingTeamSelection.value
    )
      return;
    const teamsPage = deps.teamBridge;
    if (!teamsPage?.openJoinFromAccounts) {
      deps.notify('Team 管理模块尚未就绪，请稍后重试');
      return;
    }
    const teamId = targetTeam.value.team_id;
    const req = teamSelectionRequest.start();
    submittingTeamSelection.value = true;
    const current = () => req.isCurrent() && deps.isAccountsVisible() && !req.signal.aborted;
    try {
      const context = deps.getActionContext();
      const frozen = await teamsApi.freezeAccountSelection(teamId, context.querySnapshot, req.signal);
      if (!current() || targetTeam.value?.team_id !== teamId) return;
      targetTeam.value = null;
      await teamsPage.openJoinFromAccounts({
        mode: 'selection',
        selectionId: frozen.selection_id,
        selectionRevision: frozen.selection_revision,
        selectedCount: frozen.matched_count,
        targetTeamId: teamId,
      });
    } catch (cause) {
      if (!current()) return;
      deps.notify(cause instanceof Error ? cause.message : '固定筛选名单失败，请稍后重试');
    } finally {
      if (req.isCurrent()) {
        req.finish();
        submittingTeamSelection.value = false;
      }
    }
  }

  function exitTeamCandidateMode() {
    const teamId = targetTeam.value?.team_id;
    clearTeamCandidateMode();
    if (teamId) {
      deps.teamBridge?.navigate?.({
        view: 'detail',
        team_id: teamId,
        section: 'members',
      });
    }
  }

  function openTeamJoin(context: AccountActionContext) {
    if (!context.accountIds.length) {
      deps.notify('请先选择账号');
      return;
    }
    const teamId = targetTeam.value?.team_id || null;
    if (teamId) clearTeamCandidateMode();
    const teamsPage = deps.teamBridge;
    if (!teamsPage?.openJoinFromAccounts) {
      deps.notify('Team 管理模块尚未就绪，请稍后重试');
      return;
    }
    void teamsPage.openJoinFromAccounts({
      mode: 'explicit',
      accountIds: [...context.accountIds],
      expectedEmails: { ...context.expectedEmails },
      targetTeamId: teamId,
    });
  }

  return {
    targetTeam,
    submittingTeamSelection,
    invalidateTeamSelection,
    clearTeamCandidateMode,
    enterTeamCandidateMode,
    submitSelectedToTargetTeam,
    submitFilteredToTargetTeam,
    exitTeamCandidateMode,
    openTeamJoin,
  };
}
