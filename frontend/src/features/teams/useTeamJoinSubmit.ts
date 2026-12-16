import { TeamApiError } from '../../api/teams';
import type { JoinPreviewTargetPayload, TeamDecimalId } from './contracts';
import { teamReasonLabel } from './statusLabels';
import type { TeamJoinEmit, TeamJoinProps, TeamJoinState } from './teamJoinState';

interface TeamJoinSubmitReads {
  buildTargetPayload: () => JoinPreviewTargetPayload | null;
  runPreview: (teamId: TeamDecimalId) => Promise<void>;
  selectAndLoadTeam: (teamId: TeamDecimalId) => Promise<void>;
  loadReceiptPage: (nextPage: number) => Promise<void>;
}

export function useTeamJoinSubmit(
  props: TeamJoinProps,
  state: TeamJoinState,
  emit: TeamJoinEmit,
  reads: TeamJoinSubmitReads,
) {
  const {
    canConfirmJoin,
    selectedTeam,
    preview,
    dialogEpoch,
    submitting,
    submitError,
    submitNotice,
    receipt,
    stage,
  } = state;
  const { buildTargetPayload, runPreview, selectAndLoadTeam, loadReceiptPage } = reads;

  async function confirmJoin() {
    if (!canConfirmJoin.value || !selectedTeam.value || !preview.value) return;
    const payload = buildTargetPayload();
    if (!payload) return;
    const submittedTeamId = selectedTeam.value.id;
    const submittedEpoch = dialogEpoch.value;

    submitting.value = true;
    submitError.value = '';
    submitNotice.value = '';

    try {
      const res = await props.api.submitJoin(submittedTeamId, payload);
      emit('submitted', res, submittedTeamId);
      if (submittedEpoch !== dialogEpoch.value) return;
      receipt.value = res;
      stage.value = 'receipt';
      emit('notify', '批量加入请求已持久受理，逐项结果见回执。实际入组结果可在邀请列表或任务中心追踪。');
      await loadReceiptPage(1);
    } catch (err) {
      if (submittedEpoch !== dialogEpoch.value) return;
      if (err instanceof TeamApiError) {
        if (
          err.status === 409 &&
          (err.code === 'team_revision_conflict' || err.code === 'revision_conflict')
        ) {
          submitNotice.value = '工作区状态已变更，已自动重新核算最新席位与名单，请二次确认后提交。';
          await selectAndLoadTeam(submittedTeamId);
          return;
        }
        if (err.status === 409 && err.code === 'team_limit_required') {
          submitNotice.value = '需要先配置本地计划人数上限，已重新加载席位核算。';
          await runPreview(submittedTeamId);
          return;
        }
        submitError.value = err.message || teamReasonLabel(err.code);
      } else {
        submitError.value = err instanceof Error ? err.message : '发起加入请求失败';
      }
    } finally {
      if (submittedEpoch === dialogEpoch.value) submitting.value = false;
    }
  }

  return { confirmJoin };
}
