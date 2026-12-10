import { buildQuery, teamEnvelopeRequest } from './request';
import { teamDecimalId } from './ids';
import type {
  TeamListResponse,
  TeamDetailResponse,
  BindingProbeDTO,
  TeamMembersListResponse,
  TeamInvitationDTO,
  TeamInvitationsListResponse,
  TeamCandidatesListResponse,
  CandidateResolveResponse,
  JoinPreviewResponse,
  JoinRequestItemsResponse,
  TeamsApi,
} from './contracts';

export function createTeamQueries(): Pick<
  TeamsApi,
  | 'list'
  | 'detail'
  | 'getBindingProbe'
  | 'listMembers'
  | 'listInvitations'
  | 'getInvitation'
  | 'listCandidates'
  | 'resolveCandidates'
  | 'previewJoin'
  | 'getJoinRequest'
> {
  return {
    list: (query, signal) =>
      teamEnvelopeRequest<TeamListResponse>(`/api/teams${buildQuery(query)}`, { signal }),

    detail: (teamId, signal) =>
      teamEnvelopeRequest<TeamDetailResponse>(`/api/teams/${teamDecimalId(teamId, 'Team ID')}`, { signal }),

    getBindingProbe: (probeId, signal) =>
      teamEnvelopeRequest<BindingProbeDTO>(
        `/api/teams/binding-probes/${teamDecimalId(probeId, '核验单 ID')}`,
        { signal },
      ),

    listMembers: (teamId, query, signal) =>
      teamEnvelopeRequest<TeamMembersListResponse>(
        `/api/teams/${teamDecimalId(teamId, 'Team ID')}/members${buildQuery(query)}`,
        { signal },
      ),

    listInvitations: (teamId, query, signal) =>
      teamEnvelopeRequest<TeamInvitationsListResponse>(
        `/api/teams/${teamDecimalId(teamId, 'Team ID')}/invitations${buildQuery(query)}`,
        { signal },
      ),

    getInvitation: async (teamId, invitationId, signal) => {
      const detail = await teamEnvelopeRequest<{ invitation: TeamInvitationDTO }>(
        `/api/teams/${teamDecimalId(teamId, 'Team ID')}/invitations/${teamDecimalId(invitationId, '邀请记录 ID')}`,
        { signal },
      );
      return detail.invitation;
    },

    listCandidates: (teamId, query, signal) =>
      teamEnvelopeRequest<TeamCandidatesListResponse>(
        `/api/teams/${teamDecimalId(teamId, 'Team ID')}/candidates${buildQuery(query)}`,
        { signal },
      ),

    resolveCandidates: (teamId, values, signal) =>
      teamEnvelopeRequest<CandidateResolveResponse>(
        `/api/teams/${teamDecimalId(teamId, 'Team ID')}/candidates/resolve`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ values: [...values] }),
          signal,
        },
      ),

    previewJoin: (teamId, payload, signal) =>
      teamEnvelopeRequest<JoinPreviewResponse>(
        `/api/teams/${teamDecimalId(teamId, 'Team ID')}/join-preview`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
          signal,
        },
      ),

    getJoinRequest: (teamId, joinRequestId, query = {}, signal) =>
      teamEnvelopeRequest<JoinRequestItemsResponse>(
        `/api/teams/${teamDecimalId(teamId, 'Team ID')}/join-requests/${teamDecimalId(joinRequestId, '入组请求 ID')}${buildQuery(query)}`,
        { signal },
      ),
  };
}
