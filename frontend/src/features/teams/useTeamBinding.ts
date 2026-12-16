import { onBeforeUnmount, watch } from 'vue';
import { createTeamBindingState, type TeamBindingEmit, type TeamBindingProps } from './teamBindingState';
import { useTeamBindingAccounts } from './useTeamBindingAccounts';
import { useTeamManagerAssociations } from './useTeamManagerAssociations';
import { useTeamBindingProbe } from './useTeamBindingProbe';
import { useTeamBindingSubmit } from './useTeamBindingSubmit';

export function useTeamBinding(props: TeamBindingProps, emit: TeamBindingEmit) {
  const state = createTeamBindingState(props);
  const {
    searchQuery,
    accountsLoading,
    accountsError,
    accounts,
    selectedAccountId,
    probe,
    probeError,
    selectedWorkspaceId,
    displayNameInput,
    plannedLimitInput,
    formError,
    conflictExistingTeamId,
    forceProbeExpired,
    nowMs,
    submitting,
    dialogSession,
    isActiveDialog,
  } = state;
  const accountQuery = useTeamBindingAccounts(state);
  const { abortSearch, fetchAccounts, clearSearchTimer, hasSearchController } = accountQuery;
  const { abortManagerAssociations, fetchManagerAssociations, resetManagerAssociations } =
    useTeamManagerAssociations(props, state);
  const probing = useTeamBindingProbe(props, state);
  const { abortProbePolling, clearProbeTimers, resumeProbe } = probing;
  const { submit } = useTeamBindingSubmit(props, state, emit);

  function clearTimers() {
    clearProbeTimers();
    clearSearchTimer();
  }

  function resetState() {
    abortSearch();
    abortProbePolling();
    abortManagerAssociations();
    clearTimers();
    searchQuery.value = '';
    accountsLoading.value = false;
    accountsError.value = '';
    accounts.value = [];
    resetManagerAssociations();
    selectedAccountId.value = null;
    probe.value = null;
    probeError.value = '';
    selectedWorkspaceId.value = '';
    displayNameInput.value = '';
    plannedLimitInput.value = '';
    formError.value = '';
    conflictExistingTeamId.value = null;
    forceProbeExpired.value = false;
    nowMs.value = Date.now();
  }

  function requestClose() {
    if (submitting.value) return;
    abortSearch();
    abortProbePolling();
    abortManagerAssociations();
    emit('close');
  }

  watch(
    [() => props.open, () => props.mode, () => props.team?.id, () => props.team?.workspace_id],
    () => {
      ++dialogSession.value;
      submitting.value = false;
      resetState();
      if (isActiveDialog.value) {
        void fetchAccounts();
        void fetchManagerAssociations();
      }
    },
    { immediate: true, flush: 'sync' },
  );

  watch(
    isActiveDialog,
    (active) => {
      if (!active) {
        abortSearch();
        abortProbePolling();
        abortManagerAssociations();
        clearTimers();
        return;
      }
      if (!hasSearchController()) void fetchAccounts();
      void fetchManagerAssociations();
      resumeProbe();
    },
    { flush: 'sync' },
  );

  onBeforeUnmount(() => {
    ++dialogSession.value;
    abortSearch();
    abortProbePolling();
    abortManagerAssociations();
    clearTimers();
  });

  return { ...state, ...accountQuery, ...probing, fetchManagerAssociations, submit, requestClose };
}
