import { TeamApiError } from '../../api/teams';
import type { TeamDecimalId } from './contracts';
import { isAbortError, type TeamJoinEmit, type TeamJoinProps, type TeamJoinState } from './teamJoinState';

export function useTeamJoinLimit(
  props: TeamJoinProps,
  state: TeamJoinState,
  emit: TeamJoinEmit,
  runPreview: (teamId: TeamDecimalId) => Promise<void>,
) {
  const {
    isActiveDialog,
    selectedTeam,
    selectedTeamId,
    availableTeams,
    savingLimit,
    inlineLimitInput,
    limitError,
    dialogEpoch,
  } = state;
  let limitController: AbortController | null = null;

  function abortLimit() {
    if (limitController) {
      limitController.abort();
      limitController = null;
      savingLimit.value = false;
    }
  }

  async function saveInlinePlannedLimit() {
    if (!isActiveDialog.value || !selectedTeam.value || savingLimit.value) return;
    limitError.value = '';
    const raw = inlineLimitInput.value.trim();
    if (!/^[1-9]\d*$/.test(raw)) {
      limitError.value = '请输入大于 0 的正整数作为本地计划人数上限';
      return;
    }
    const parsed = Number(raw);
    if (!Number.isSafeInteger(parsed) || parsed <= 0) {
      limitError.value = '本地计划人数上限数值超出有效范围';
      return;
    }

    const savedTeamId = selectedTeam.value.id;
    const savedRevision = selectedTeam.value.revision;
    const savedEpoch = dialogEpoch.value;
    const controller = new AbortController();
    limitController = controller;
    const isCurrentSave = () =>
      !controller.signal.aborted &&
      savedEpoch === dialogEpoch.value &&
      isActiveDialog.value &&
      selectedTeam.value?.id === savedTeamId &&
      selectedTeamId.value === savedTeamId;
    savingLimit.value = true;
    try {
      const res = await props.api.updateTeam(
        savedTeamId,
        {
          expected_revision: savedRevision,
          planned_member_limit: parsed,
        },
        controller.signal,
      );
      if (!isCurrentSave()) return;
      if (res.team.id !== savedTeamId) {
        throw new Error('保存响应的工作区与当前目标不一致，请刷新后重试');
      }
      selectedTeam.value = res.team;
      const idx = availableTeams.value.findIndex((t) => t.id === res.team.id);
      if (idx >= 0) {
        availableTeams.value.splice(idx, 1, res.team);
      }
      emit('teamUpdated', res.team);
      emit('notify', '本地计划人数上限已更新，正在重新核算席位');
      await runPreview(savedTeamId);
    } catch (err) {
      if (isAbortError(err) || !isCurrentSave()) return;
      limitError.value =
        err instanceof TeamApiError
          ? err.message
          : err instanceof Error
            ? err.message
            : '设置本地计划人数上限失败';
    } finally {
      if (limitController === controller) {
        limitController = null;
        savingLimit.value = false;
      }
    }
  }

  return { saveInlinePlannedLimit, abortLimit };
}
