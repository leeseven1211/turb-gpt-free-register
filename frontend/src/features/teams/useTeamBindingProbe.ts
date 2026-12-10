import { TeamApiError } from '../../api/teams';
import { teamDecimalId, type BindingProbeDTO, type BindingProbeWorkspaceDTO, type TeamDecimalId } from './contracts';
import { teamReasonLabel } from './statusLabels';
import { isAbortError, type TeamBindingProps, type TeamBindingState } from './teamBindingState';

export function useTeamBindingProbe(props: TeamBindingProps, state: TeamBindingState) {
  const { isActiveDialog, isChangeManager, selectedAccountId, probe, probeLoading, probeError,
    selectedWorkspaceId, nowMs, isProbeRunning, isProbeExpired, isWorkspaceSelectable,
    submitting, formError, conflictExistingTeamId, forceProbeExpired } = state;
  let probeController: AbortController | null = null;
  let pollTimer: number | null = null;
  let expiryTimer: number | null = null;

  function clearExpiryTimer() {
    if (expiryTimer !== null) {
      window.clearInterval(expiryTimer);
      expiryTimer = null;
    }
  }

  function clearProbeTimers() {
    if (pollTimer !== null) {
      window.clearTimeout(pollTimer);
      pollTimer = null;
    }
    clearExpiryTimer();
  }

  function abortProbePolling() {
    if (pollTimer !== null) {
      window.clearTimeout(pollTimer);
      pollTimer = null;
    }
    if (probeController) {
      probeController.abort();
      probeController = null;
    }
    probeLoading.value = false;
  }

  function selectAccount(accountId: TeamDecimalId) {
    if (isProbeRunning.value || submitting.value) return;
    if (selectedAccountId.value !== accountId) {
      abortProbePolling();
      clearExpiryTimer();
      probe.value = null;
      probeError.value = '';
      selectedWorkspaceId.value = '';
      forceProbeExpired.value = false;
    }
    selectedAccountId.value = accountId;
    formError.value = '';
    conflictExistingTeamId.value = null;
  }

  function applySuggestedWorkspace(probeData: BindingProbeDTO) {
    const workspaces = probeData.workspaces || [];
    if (isChangeManager.value) {
      const target = workspaces.find(ws => isWorkspaceSelectable(ws));
      selectedWorkspaceId.value = target?.workspace_id ?? '';
      return;
    }
    if (
      probeData.suggested_workspace_id &&
      workspaces.some(
        ws => ws.workspace_id === probeData.suggested_workspace_id && isWorkspaceSelectable(ws),
      )
    ) {
      selectedWorkspaceId.value = probeData.suggested_workspace_id;
      return;
    }
    const selectableList = workspaces.filter(isWorkspaceSelectable);
    selectedWorkspaceId.value =
      selectableList.length === 1 ? selectableList[0]!.workspace_id : '';
  }

  function ensureExpiryTimer() {
    if (expiryTimer !== null) return;
    expiryTimer = window.setInterval(() => {
      nowMs.value = Date.now();
    }, 5000);
  }

  async function pollProbeOnce(probeId: TeamDecimalId, controller: AbortController) {
    if (!isActiveDialog.value || controller.signal.aborted) return;
    try {
      const nextProbe = await props.api.getBindingProbe(probeId, controller.signal);
      if (controller.signal.aborted || !isActiveDialog.value) return;
      probe.value = nextProbe;
      nowMs.value = Date.now();

      if (nextProbe.status === 'queued' || nextProbe.status === 'running') {
        pollTimer = window.setTimeout(() => {
          pollTimer = null;
          void pollProbeOnce(probeId, controller);
        }, 1500);
        return;
      }

      probeLoading.value = false;
      if (nextProbe.status === 'success') {
        applySuggestedWorkspace(nextProbe);
        ensureExpiryTimer();
      } else if (nextProbe.status === 'failed' || nextProbe.status === 'interrupted' || nextProbe.status === 'cancelled') {
        probeError.value =
          nextProbe.error_info?.message ||
          teamReasonLabel(nextProbe.error_info?.code) ||
          '工作区核验失败';
      }
    } catch (err) {
      if (isAbortError(err) || controller.signal.aborted) return;
      probeLoading.value = false;
      probeError.value =
        err instanceof TeamApiError
          ? err.message
          : err instanceof Error
            ? err.message
            : '轮询探测状态失败';
    }
  }

  async function startProbe(accountIdOverride?: TeamDecimalId) {
    const targetId = accountIdOverride ?? selectedAccountId.value;
    if (!targetId || submitting.value) return;

    selectedAccountId.value = targetId;
    abortProbePolling();
    const controller = new AbortController();
    probeController = controller;

    probeLoading.value = true;
    probeError.value = '';
    formError.value = '';
    conflictExistingTeamId.value = null;
    forceProbeExpired.value = false;
    selectedWorkspaceId.value = '';
    probe.value = null;

    try {
      const created = await props.api.createBindingProbe(
        {
          manager_account_id: teamDecimalId(targetId, '管理母号 ID'),
          ...(isChangeManager.value && props.team
            ? { target_workspace_id: props.team.workspace_id }
            : {}),
        },
        controller.signal,
      );
      if (controller.signal.aborted || !isActiveDialog.value) return;

      await pollProbeOnce(created.probe_id, controller);
    } catch (err) {
      if (isAbortError(err) || controller.signal.aborted) return;
      probeLoading.value = false;
      probeError.value =
        err instanceof TeamApiError
          ? err.message
          : err instanceof Error
            ? err.message
            : '发起绑定探测失败';
    }
  }

  function selectWorkspace(ws: BindingProbeWorkspaceDTO) {
    if (!isWorkspaceSelectable(ws) || submitting.value || isProbeExpired.value) return;
    selectedWorkspaceId.value = ws.workspace_id;
    formError.value = '';
    conflictExistingTeamId.value = null;
  }

  function resumeProbe() {
    if (probe.value?.status === 'queued' || probe.value?.status === 'running') {
      const controller = new AbortController();
      probeController = controller;
      probeLoading.value = true;
      void pollProbeOnce(probe.value.id, controller);
    } else if (probe.value?.status === 'success') {
      nowMs.value = Date.now();
      ensureExpiryTimer();
    }
  }

  return { abortProbePolling, clearProbeTimers, selectAccount, startProbe, selectWorkspace, resumeProbe };
}
