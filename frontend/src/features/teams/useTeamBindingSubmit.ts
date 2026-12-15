import { TeamApiError } from '../../api/teams';
import { optionalTeamDecimalId } from './contracts';
import { teamReasonLabel } from './statusLabels';
import type { TeamBindingEmit, TeamBindingProps, TeamBindingState } from './teamBindingState';

export function useTeamBindingSubmit(
  props: TeamBindingProps,
  state: TeamBindingState,
  emit: TeamBindingEmit,
) {
  const {
    isActiveDialog,
    isChangeManager,
    canSubmit,
    probe,
    selectedWorkspace,
    dialogSession,
    formError,
    conflictExistingTeamId,
    displayNameInput,
    plannedLimitInput,
    submitting,
    forceProbeExpired,
  } = state;

  function parsePlannedLimit(): { ok: true; value: number | null } | { ok: false; message: string } {
    const raw = plannedLimitInput.value.trim();
    if (!raw) return { ok: true, value: null };
    if (!/^[1-9]\d*$/.test(raw)) {
      return { ok: false, message: '本地计划人数上限必须为大于 0 的整数，或留空不设上限' };
    }
    const num = Number(raw);
    if (!Number.isSafeInteger(num) || num <= 0) {
      return { ok: false, message: '本地计划人数上限数值超出有效范围' };
    }
    return { ok: true, value: num };
  }

  async function submit() {
    if (!isActiveDialog.value || !canSubmit.value || !probe.value || !selectedWorkspace.value) return;
    const session = dialogSession.value;
    const current = () => session === dialogSession.value && props.open;
    const currentProbe = probe.value;
    const workspace = selectedWorkspace.value;
    const targetTeam = props.team;
    formError.value = '';
    conflictExistingTeamId.value = null;

    if (!isChangeManager.value) {
      const trimmedName = displayNameInput.value.trim();
      if (trimmedName.length > 120) {
        formError.value = '本地显示别名不能超过 120 个字符';
        return;
      }
      const parsedLimit = parsePlannedLimit();
      if (!parsedLimit.ok) {
        formError.value = parsedLimit.message;
        return;
      }

      submitting.value = true;
      try {
        const res = await props.api.createTeam({
          manager_account_id: currentProbe.manager_account.id,
          workspace_id: workspace.workspace_id,
          probe_id: currentProbe.id,
          probe_revision: currentProbe.revision,
          display_name: trimmedName || null,
          planned_member_limit: parsedLimit.value,
        });
        if (!current()) return;
        emit('notify', '工作区绑定成功，正在后台同步成员快照');
        emit('bound', res.team);
        emit('close');
      } catch (err) {
        if (!current()) return;
        if (err instanceof TeamApiError) {
          if (err.code === 'team_probe_expired' || err.code === 'probe_expired') {
            forceProbeExpired.value = true;
            formError.value = '核验结果已过期，请重新探测后再提交';
            return;
          }
          if (err.code === 'team_already_bound') {
            const existingId = optionalTeamDecimalId(err.details.existing_team_id);
            conflictExistingTeamId.value = existingId;
            formError.value = err.message || '该工作区已在本地绑定，可直接打开已有 Team';
            return;
          }
          formError.value = err.message || teamReasonLabel(err.code);
        } else {
          formError.value = err instanceof Error ? err.message : '绑定工作区失败';
        }
      } finally {
        if (current()) submitting.value = false;
      }
      return;
    }

    if (!targetTeam) return;
    submitting.value = true;
    try {
      const res = await props.api.updateTeam(targetTeam.id, {
        expected_revision: targetTeam.revision,
        manager_account_id: currentProbe.manager_account.id,
        probe_id: currentProbe.id,
        probe_revision: currentProbe.revision,
      });
      if (!current()) return;
      emit('notify', '管理母号已更换');
      emit('managerUpdated', res.team);
      emit('close');
    } catch (err) {
      if (!current()) return;
      if (err instanceof TeamApiError) {
        if (err.code === 'team_probe_expired' || err.code === 'probe_expired') {
          forceProbeExpired.value = true;
          formError.value = '核验结果已过期，请重新探测后再提交';
          return;
        }
        formError.value = err.message || teamReasonLabel(err.code);
      } else {
        formError.value = err instanceof Error ? err.message : '更换管理母号失败';
      }
    } finally {
      if (current()) submitting.value = false;
    }
  }

  return { submit };
}
