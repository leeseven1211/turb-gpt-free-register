import { readUnfilteredTeamWorkspacePage } from '../../api/teams/workspaceQueries';
import { TeamApiError } from '../../api/teams';
import type { JoinPreviewTargetPayload, TeamDecimalId } from './contracts';
import { isAbortError, type TeamJoinProps, type TeamJoinState } from './teamJoinState';

export function useTeamJoinPreview(props: TeamJoinProps, state: TeamJoinState) {
  const {
    isActiveDialog,
    availableTeams,
    teamsLoading,
    teamsError,
    selectedTeamId,
    selectedTeam,
    preview,
    previewLoading,
    previewError,
    savingLimit,
    submitting,
    submitError,
    submitNotice,
  } = state;
  let teamController: AbortController | null = null;
  let previewController: AbortController | null = null;

  function abortTeam() {
    if (teamController) {
      teamController.abort();
      teamController = null;
      teamsLoading.value = false;
    }
  }

  function abortPreview() {
    if (previewController) {
      previewController.abort();
      previewController = null;
      previewLoading.value = false;
    }
  }

  function buildTargetPayload(): JoinPreviewTargetPayload | null {
    if (!props.target) return null;
    if (props.target.mode === 'explicit') {
      const accountIds = [...(props.target.accountIds || [])];
      if (!accountIds.length) return null;
      const expected = props.target.expectedEmails;
      return {
        account_ids: accountIds,
        ...(expected && Object.keys(expected).length ? { expected_emails: expected } : {}),
      };
    }
    if (!props.target.selectionId || !props.target.selectionRevision) return null;
    return {
      selection_id: props.target.selectionId,
      selection_revision: props.target.selectionRevision,
    };
  }

  async function runPreview(teamId: TeamDecimalId) {
    const payload = buildTargetPayload();
    if (!isActiveDialog.value || !teamId || !payload) return;

    if (previewController) previewController.abort();
    const controller = new AbortController();
    previewController = controller;
    previewLoading.value = true;
    previewError.value = '';

    try {
      const res = await props.api.previewJoin(teamId, payload, controller.signal);
      if (controller.signal.aborted || !isActiveDialog.value) return;
      preview.value = res;
    } catch (err) {
      if (isAbortError(err) || controller.signal.aborted) return;
      preview.value = null;
      previewError.value =
        err instanceof TeamApiError ? err.message : err instanceof Error ? err.message : '生成加入预览失败';
    } finally {
      if (previewController === controller) {
        previewController = null;
        previewLoading.value = false;
      }
    }
  }

  async function selectAndLoadTeam(teamId: TeamDecimalId) {
    if (!teamId) return;
    selectedTeamId.value = teamId;
    const fromList = availableTeams.value.find((t) => t.id === teamId);
    if (fromList) {
      selectedTeam.value = fromList;
      await runPreview(teamId);
      return;
    }

    if (teamController) teamController.abort();
    const controller = new AbortController();
    teamController = controller;
    teamsLoading.value = true;
    teamsError.value = '';

    try {
      const detail = await props.api.detail(teamId, controller.signal);
      if (controller.signal.aborted || !isActiveDialog.value) return;
      selectedTeam.value = detail.team;
      await runPreview(detail.team.id);
    } catch (err) {
      if (isAbortError(err) || controller.signal.aborted) return;
      teamsError.value =
        err instanceof TeamApiError
          ? err.message
          : err instanceof Error
            ? err.message
            : '获取目标 Team 信息失败';
    } finally {
      if (teamController === controller) {
        teamController = null;
        teamsLoading.value = false;
      }
    }
  }

  async function loadTeamOptions() {
    if (!isActiveDialog.value) return;
    if (teamController) teamController.abort();
    const controller = new AbortController();
    teamController = controller;
    teamsLoading.value = true;
    teamsError.value = '';

    try {
      const res = await readUnfilteredTeamWorkspacePage(
        props.api,
        { page: 1, pageSize: 50 },
        controller.signal,
      );
      if (controller.signal.aborted || !isActiveDialog.value) return;
      availableTeams.value = res.items;
      if (res.items.length === 1) {
        selectedTeamId.value = res.items[0]!.id;
        selectedTeam.value = res.items[0]!;
        await runPreview(res.items[0]!.id);
      }
    } catch (err) {
      if (isAbortError(err) || controller.signal.aborted) return;
      teamsError.value =
        err instanceof TeamApiError
          ? err.message
          : err instanceof Error
            ? err.message
            : '加载可选 Team 列表失败';
    } finally {
      if (teamController === controller) {
        teamController = null;
        teamsLoading.value = false;
      }
    }
  }

  function onTeamDropdownChange(event: Event) {
    if (savingLimit.value || submitting.value) return;
    const nextId = (event.target as HTMLSelectElement).value;
    preview.value = null;
    previewError.value = '';
    submitError.value = '';
    submitNotice.value = '';
    if (!nextId) {
      selectedTeamId.value = '';
      selectedTeam.value = null;
      return;
    }
    void selectAndLoadTeam(nextId);
  }

  return {
    buildTargetPayload,
    runPreview,
    selectAndLoadTeam,
    loadTeamOptions,
    onTeamDropdownChange,
    abortTeam,
    abortPreview,
  };
}
