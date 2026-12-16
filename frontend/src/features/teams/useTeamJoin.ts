import { onBeforeUnmount, watch } from 'vue';
import { createTeamJoinState, type TeamJoinEmit, type TeamJoinProps } from './teamJoinState';
import { useTeamJoinPreview } from './useTeamJoinPreview';
import { useTeamJoinReceipt } from './useTeamJoinReceipt';
import { useTeamJoinLimit } from './useTeamJoinLimit';
import { useTeamJoinSubmit } from './useTeamJoinSubmit';

export function useTeamJoin(props: TeamJoinProps, emit: TeamJoinEmit) {
  const state = createTeamJoinState(props);
  const {
    stage,
    availableTeams,
    teamsLoading,
    teamsError,
    selectedTeamId,
    selectedTeam,
    preview,
    previewLoading,
    previewError,
    inlineLimitInput,
    savingLimit,
    limitError,
    submitting,
    submitError,
    submitNotice,
    receipt,
    receiptItems,
    receiptLoading,
    receiptError,
    isActiveDialog,
    dialogEpoch,
  } = state;
  const previewQuery = useTeamJoinPreview(props, state);
  const { runPreview, selectAndLoadTeam, loadTeamOptions, abortTeam, abortPreview } = previewQuery;
  const { loadReceiptPage, abortReceipt } = useTeamJoinReceipt(props, state);
  const { saveInlinePlannedLimit, abortLimit } = useTeamJoinLimit(props, state, emit, runPreview);
  const { confirmJoin } = useTeamJoinSubmit(props, state, emit, { ...previewQuery, loadReceiptPage });

  function abortAll() {
    abortTeam();
    abortPreview();
    abortReceipt();
    abortLimit();
  }

  function resetState() {
    dialogEpoch.value++;
    abortAll();
    stage.value = 'preview';
    availableTeams.value = [];
    teamsLoading.value = false;
    teamsError.value = '';
    selectedTeamId.value = '';
    selectedTeam.value = null;
    preview.value = null;
    previewLoading.value = false;
    previewError.value = '';
    inlineLimitInput.value = '';
    savingLimit.value = false;
    limitError.value = '';
    submitting.value = false;
    submitError.value = '';
    submitNotice.value = '';
    receipt.value = null;
    receiptItems.value = null;
    receiptLoading.value = false;
    receiptError.value = '';
  }

  async function initModal() {
    resetState();
    if (!isActiveDialog.value || !props.target) return;

    if (props.initialTeam) {
      selectedTeam.value = props.initialTeam;
      selectedTeamId.value = props.initialTeam.id;
      await runPreview(props.initialTeam.id);
      return;
    }

    if (props.target.targetTeamId) {
      await selectAndLoadTeam(props.target.targetTeamId);
      return;
    }

    await loadTeamOptions();
  }

  function requestClose() {
    if (submitting.value || savingLimit.value) return;
    abortAll();
    emit('close');
  }

  watch(
    () => [props.open, props.initialTeam?.id, props.target],
    () => {
      if (!props.open) {
        dialogEpoch.value++;
        abortAll();
        submitting.value = false;
        return;
      }
      resetState();
      if (props.visible) void initModal();
    },
    { immediate: true },
  );

  watch(
    () => props.visible,
    (visible) => {
      if (!visible) {
        abortAll();
        return;
      }
      if (!props.open) return;
      if (stage.value === 'receipt' && receipt.value) return;
      if (!selectedTeam.value) void initModal();
      else if (!preview.value) void runPreview(selectedTeam.value.id);
    },
  );

  onBeforeUnmount(() => {
    dialogEpoch.value++;
    abortAll();
  });

  return { ...state, ...previewQuery, saveInlinePlannedLimit, confirmJoin, loadReceiptPage, requestClose };
}
