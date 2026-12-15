import { teamMutate } from './request';
import { teamDecimalId } from './ids';
import { freezeTeamAccountSelection } from './selectionCommand';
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
} from './contracts';

function uniqueIds(ids: readonly TeamDecimalId[], label: string): TeamDecimalId[] {
  return [...new Set(ids.map((id) => teamDecimalId(id, label)))];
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
      return teamMutate<TeamPatchResponse>(
        `patch:${id}:${payload.expected_revision}`,
        'PATCH',
        `/api/teams/${id}`,
        payload,
        signal,
      );
    },

    deleteTeam: (teamId, payload, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<TeamDeleteResponse>(
        `delete:${id}:${payload.expected_revision}`,
        'DELETE',
        `/api/teams/${id}`,
        payload,
        signal,
      );
    },

    syncTeam: (teamId, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<TeamSyncActionResponse>(`sync:${id}`, 'POST', `/api/teams/${id}/sync`, {}, signal);
    },

    syncTeamsBulk: (teamIds, signal) =>
      teamMutate<TeamSyncBulkResponse>(
        'sync_bulk',
        'POST',
        '/api/teams/sync-bulk',
        { team_ids: uniqueIds(teamIds, 'Team ID') },
        signal,
      ),

    reverifyTeam: (teamId, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<TeamSyncActionResponse>(
        `reverify:${id}`,
        'POST',
        `/api/teams/${id}/reverify`,
        {},
        signal,
      );
    },

    changeMemberRoles: (teamId, payload, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<TeamSyncActionResponse>(
        `member_roles:${id}`,
        'POST',
        `/api/teams/${id}/members/roles`,
        { ...payload, member_ids: uniqueIds(payload.member_ids, '成员 ID') },
        signal,
      );
    },

    leaveMembers: (teamId, payload, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<TeamSyncActionResponse>(
        `member_leave:${id}`,
        'POST',
        `/api/teams/${id}/members/leave`,
        { ...payload, member_ids: uniqueIds(payload.member_ids, '成员 ID') },
        signal,
      );
    },

    removeMembers: (teamId, payload, signal) => {
      const id = teamDecimalId(teamId, 'Team ID');
      return teamMutate<TeamSyncActionResponse>(
        `member_remove:${id}`,
        'POST',
        `/api/teams/${id}/members/remove`,
        { ...payload, member_ids: uniqueIds(payload.member_ids, '成员 ID') },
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
        `external_invite:${id}`,
        'POST',
        `/api/teams/${id}/invitations/external`,
        payload,
        signal,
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
      return teamMutate<InvitationBulkActionResponse>(
        `inv_continue_bulk:${tId}`,
        'POST',
        `/api/teams/${tId}/invitations/continue-bulk`,
        { invitation_ids: uniqueIds(invitationIds, '邀请记录 ID') },
        signal,
      );
    },

    retryInvitationsBulk: (teamId, invitationIds, signal) => {
      const tId = teamDecimalId(teamId, 'Team ID');
      return teamMutate<InvitationBulkActionResponse>(
        `inv_retry_bulk:${tId}`,
        'POST',
        `/api/teams/${tId}/invitations/retry-bulk`,
        { invitation_ids: uniqueIds(invitationIds, '邀请记录 ID') },
        signal,
      );
    },

    freezeAccountSelection: freezeTeamAccountSelection,
  };
}
