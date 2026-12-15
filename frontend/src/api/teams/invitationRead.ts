import type { TeamDecimalId, TeamInvitationsListResponse, TeamInvitationsQuery, TeamsApi } from './contracts';

export interface TeamInvitationFilters {
  q: string;
  invitationState: string;
  membershipState: string;
  executionStatus: string;
  stage: string;
  joinRequestId: string;
}

interface TeamInvitationPage {
  page: number;
  pageSize: number;
  filters: TeamInvitationFilters;
}

type WireFacets = NonNullable<TeamInvitationsListResponse['facets']>;

export interface TeamInvitationFacets {
  invitationState?: WireFacets['invitation_state'];
  membershipState?: WireFacets['membership_state'];
  executionStatus?: WireFacets['execution_status'];
  stage?: WireFacets['stage'];
}

export function readTeamInvitations(
  api: Pick<TeamsApi, 'listInvitations'>,
  teamId: TeamDecimalId,
  query: TeamInvitationPage,
  options: { includeFacets?: boolean },
  signal?: AbortSignal,
): Promise<TeamInvitationsListResponse> {
  const { page, pageSize, filters } = query;
  const params: TeamInvitationsQuery = {
    page_size: pageSize,
    include_facets: options.includeFacets === false ? '0' : '1',
    ...(filters.q ? { q: filters.q } : {}),
    ...(filters.invitationState
      ? { invitation_state: filters.invitationState as TeamInvitationsQuery['invitation_state'] }
      : {}),
    ...(filters.membershipState
      ? { membership_state: filters.membershipState as TeamInvitationsQuery['membership_state'] }
      : {}),
    ...(filters.executionStatus
      ? { execution_status: filters.executionStatus as TeamInvitationsQuery['execution_status'] }
      : {}),
    ...(filters.stage ? { stage: filters.stage as TeamInvitationsQuery['stage'] } : {}),
    ...(filters.joinRequestId ? { join_request_id: filters.joinRequestId } : {}),
    page,
  };
  return api.listInvitations(teamId, params, signal);
}

export function readTrackedTeamJoinRequest(
  api: Pick<TeamsApi, 'getJoinRequest'>,
  teamId: TeamDecimalId,
  requestId: TeamDecimalId,
  signal?: AbortSignal,
) {
  return api.getJoinRequest(teamId, requestId, { page: 1, page_size: 1 }, signal);
}

export function projectTeamInvitationFacets(
  facets: TeamInvitationsListResponse['facets'],
): TeamInvitationFacets | undefined {
  if (!facets || Object.keys(facets).length === 0) return;
  const {
    invitation_state: invitationState,
    membership_state: membershipState,
    execution_status: executionStatus,
    stage,
    ...otherFacets
  } = facets;
  return {
    ...otherFacets,
    ...(invitationState ? { invitationState } : {}),
    ...(membershipState ? { membershipState } : {}),
    ...(executionStatus ? { executionStatus } : {}),
    ...(stage ? { stage } : {}),
  };
}
