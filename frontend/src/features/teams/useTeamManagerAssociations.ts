import { readUnfilteredTeamWorkspacePage } from '../../api/teams/workspaceQueries';
import type { TeamDTO, TeamDecimalId } from './contracts';
import type { TeamBindingProps, TeamBindingState } from './teamBindingState';

export function useTeamManagerAssociations(props: TeamBindingProps, state: TeamBindingState) {
  const {
    isActiveDialog,
    dialogSession,
    localManagerTeamsByAccountId,
    managerAssociationsLoading,
    managerAssociationsError,
  } = state;
  let managerAssociationsController: AbortController | null = null;
  let managerAssociationsLoaded = false;

  function abortManagerAssociations() {
    managerAssociationsController?.abort();
    managerAssociationsController = null;
    managerAssociationsLoading.value = false;
  }

  async function fetchManagerAssociations() {
    if (!isActiveDialog.value || managerAssociationsLoaded || managerAssociationsController) return;
    const controller = new AbortController();
    const session = dialogSession.value;
    managerAssociationsController = controller;
    managerAssociationsLoading.value = true;
    managerAssociationsError.value = '';
    const current = () =>
      session === dialogSession.value &&
      managerAssociationsController === controller &&
      isActiveDialog.value &&
      !controller.signal.aborted;
    try {
      const teamsById = new Map<TeamDecimalId, TeamDTO>();
      let page = 1;
      while (true) {
        const response = await readUnfilteredTeamWorkspacePage(
          props.api,
          { page, pageSize: 100 },
          controller.signal,
        );
        if (!current()) return;
        for (const team of response.items) teamsById.set(team.id, team);
        if (page * response.pageSize >= response.total) break;
        ++page;
      }
      const index: Record<string, TeamDTO[]> = {};
      for (const team of teamsById.values()) {
        (index[team.manager_account.id] ??= []).push(team);
      }
      localManagerTeamsByAccountId.value = index;
      managerAssociationsLoaded = true;
    } catch (err) {
      if (!current()) return;
      managerAssociationsError.value = err instanceof Error ? err.message : '读取本地关联失败';
    } finally {
      if (current()) {
        managerAssociationsController = null;
        managerAssociationsLoading.value = false;
      }
    }
  }

  function resetManagerAssociations() {
    localManagerTeamsByAccountId.value = {};
    managerAssociationsLoaded = false;
    managerAssociationsError.value = '';
  }

  return { abortManagerAssociations, fetchManagerAssociations, resetManagerAssociations };
}
