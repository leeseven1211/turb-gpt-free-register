import { TeamApiError, teamEnvelopeRequest, teamMutate } from './request';
import { teamDecimalId } from './ids';
import type {
  TeamDecimalId,
  BindingProbeCreateResponse,
  TeamSyncActionResponse,
  TeamCreateResponse,
  TeamPatchResponse,
  TeamDeleteResponse,
  TeamSyncBulkResponse,
  JoinRequestDTO,
  InvitationActionResponse,
  InvitationBulkActionResponse,
  TeamsApi,
  FrozenTeamSelection,
} from './contracts';

interface BulkSelectionReceipt {
  id: TeamDecimalId;
  state: 'preparing' | 'ready' | 'failed';
  selection_revision: number | null;
  target_count: number | null;
  error_code?: string | null;
}

function abortSelectionWait(signal?: AbortSignal): void {
  if (signal?.aborted) throw new DOMException('名单准备已取消', 'AbortError');
}

function waitForSelection(signal?: AbortSignal): Promise<void> {
  abortSelectionWait(signal);
  return new Promise((resolve, reject) => {
    const finish = () => {
      signal?.removeEventListener('abort', abort);
      resolve();
    };
    const timer = setTimeout(finish, 750);
    const abort = () => {
      clearTimeout(timer);
      signal?.removeEventListener('abort', abort);
      reject(new DOMException('名单准备已取消', 'AbortError'));
    };
    signal?.addEventListener('abort', abort, { once: true });
  });
}

function frozenSelection(data: BulkSelectionReceipt): FrozenTeamSelection {
  if (
    !Number.isSafeInteger(data.selection_revision) || Number(data.selection_revision) < 1 ||
    !Number.isSafeInteger(data.target_count) || Number(data.target_count) < 0
  ) {
    throw new TeamApiError('名单响应缺少有效的修订号或目标数量，请重新准备名单', 502, {
      code: 'selection_response_invalid',
    });
  }
  return {
    selection_id: teamDecimalId(data.id, '快照选择 ID'),
    selection_revision: data.selection_revision as number,
    matched_count: data.target_count as number,
  };
}

export function createTeamCommands(): Pick<
  TeamsApi,
  | 'createBindingProbe'
  | 'createTeam'
  | 'updateTeam'
  | 'deleteTeam'
  | 'syncTeam'
  | 'syncTeamsBulk'
  | 'reverifyTeam'
  | 'changeMemberRoles'
  | 'leaveMembers'
  | 'removeMembers'
  | 'submitJoin'
  | 'inviteExternal'
  | 'continueInvitation'
  | 'retryInvitation'
  | 'continueInvitationsBulk'
  | 'retryInvitationsBulk'
  | 'freezeAccountSelection'
> {
  return {
    createBindingProbe: (payload, signal) =>
      teamMutate<BindingProbeCreateResponse>(
        'binding_probe',
        'POST',
        '/api/teams/binding-probes',
        {
          manager_account_id: teamDecimalId(payload.manager_account_id, '管理母号 ID'),
          ...(payload.target_workspace_id ? { target_workspace_id: payload.target_workspace_id } : {}),
        },
        signal,
      ),

    createTeam: (payload, signal) =>
      teamMutate<TeamCreateResponse>(
        `bind:${payload.workspace_id}`,
        'POST',
        '/api/teams',
        {
          ...payload,
          manager_account_id: teamDecimalId(payload.manager_account_id, '管理母号 ID'),
          probe_id: teamDecimalId(payload.probe_id, '核验单 ID'),
        },
        signal,
      ),

    updateTeam: (teamId, payload, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<TeamPatchResponse>(`patch:${id}:${payload.expected_revision}`, 'PATCH', `/api/teams/${id}`, payload, signal);
    },

    deleteTeam: (teamId, payload, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<TeamDeleteResponse>(`delete:${id}:${payload.expected_revision}`, 'DELETE', `/api/teams/${id}`, payload, signal);
    },

    syncTeam: (teamId, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<TeamSyncActionResponse>(`sync:${id}`, 'POST', `/api/teams/${id}/sync`, {}, signal);
    },

    syncTeamsBulk: (teamIds, signal) => {
      const normalized = [...new Set(teamIds.map(id => teamDecimalId(id, 'Team ID')))];
      return teamMutate<TeamSyncBulkResponse>('sync_bulk', 'POST', '/api/teams/sync-bulk', { team_ids: normalized }, signal);
    },

    reverifyTeam: (teamId, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<TeamSyncActionResponse>(`reverify:${id}`, 'POST', `/api/teams/${id}/reverify`, {}, signal);
    },

    changeMemberRoles: (teamId, payload, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<TeamSyncActionResponse>(
        `member_roles:${id}`,
        'POST',
        `/api/teams/${id}/members/roles`,
        { ...payload, member_ids: [...new Set(payload.member_ids.map(memberId => teamDecimalId(memberId, '成员 ID')))] },
        signal,
      );
    },

    leaveMembers: (teamId, payload, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<TeamSyncActionResponse>(
        `member_leave:${id}`,
        'POST',
        `/api/teams/${id}/members/leave`,
        { ...payload, member_ids: [...new Set(payload.member_ids.map(memberId => teamDecimalId(memberId, '成员 ID')))] },
        signal,
      );
    },

    removeMembers: (teamId, payload, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<TeamSyncActionResponse>(
        `member_remove:${id}`,
        'POST',
        `/api/teams/${id}/members/remove`,
        { ...payload, member_ids: [...new Set(payload.member_ids.map(memberId => teamDecimalId(memberId, '成员 ID')))] },
        signal,
      );
    },

    submitJoin: (teamId, payload, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<JoinRequestDTO>(`join:${id}`, 'POST', `/api/teams/${id}/join`, payload, signal);
    },

    inviteExternal: (teamId, payload, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<JoinRequestDTO>(
        `external_invite:${id}`, 'POST', `/api/teams/${id}/invitations/external`, payload, signal,
      );
    },

    continueInvitation: (teamId, invitationId, signal) => {
      const tId = teamDecimalId(teamId, 'Team ID');
      const iId = teamDecimalId(invitationId, '邀请记录 ID');
      return teamMutate<InvitationActionResponse>(
        `inv_continue:${tId}:${iId}`,
        'POST',
        `/api/teams/${tId}/invitations/${iId}/continue`,
        {},
        signal,
      );
    },

    retryInvitation: (teamId, invitationId, signal) => {
      const tId = teamDecimalId(teamId, 'Team ID');
      const iId = teamDecimalId(invitationId, '邀请记录 ID');
      return teamMutate<InvitationActionResponse>(
        `inv_retry:${tId}:${iId}`,
        'POST',
        `/api/teams/${tId}/invitations/${iId}/retry`,
        {},
        signal,
      );
    },

    continueInvitationsBulk: (teamId, invitationIds, signal) => {
      const tId = teamDecimalId(teamId, 'Team ID');
      const ids = [...new Set(invitationIds.map(id => teamDecimalId(id, '邀请记录 ID')))];
      return teamMutate<InvitationBulkActionResponse>(
        `inv_continue_bulk:${tId}`,
        'POST',
        `/api/teams/${tId}/invitations/continue-bulk`,
        { invitation_ids: ids },
        signal,
      );
    },

    retryInvitationsBulk: (teamId, invitationIds, signal) => {
      const tId = teamDecimalId(teamId, 'Team ID');
      const ids = [...new Set(invitationIds.map(id => teamDecimalId(id, '邀请记录 ID')))];
      return teamMutate<InvitationBulkActionResponse>(
        `inv_retry_bulk:${tId}`,
        'POST',
        `/api/teams/${tId}/invitations/retry-bulk`,
        { invitation_ids: ids },
        signal,
      );
    },

    freezeAccountSelection: async (teamId, query, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      let data = await teamMutate<BulkSelectionReceipt>(
        `freeze_team_join_selection:${id}`,
        'POST',
        '/api/bulk/selections',
        {
          operation: { key: 'team_join', version: 1 },
          source: { kind: 'query', query },
          parameters: { team_id: id },
        },
        signal,
      );
      const selectionId = teamDecimalId(data.id, '快照选择 ID');
      while (data.state === 'preparing') {
        await waitForSelection(signal);
        data = await teamEnvelopeRequest<BulkSelectionReceipt>(`/api/bulk/selections/${selectionId}`, { signal });
      }
      abortSelectionWait(signal);
      if (data.state === 'failed') {
        throw new TeamApiError('名单准备失败，请调整筛选条件后重试', 422, {
          code: data.error_code || 'selection_preparation_failed',
          details: { selection_id: selectionId },
        });
      }
      if (data.state !== 'ready') {
        throw new TeamApiError('名单返回了无法识别的准备状态，请重新准备名单', 502, {
          code: 'selection_response_invalid',
        });
      }
      return frozenSelection(data);
    },
  };
}
