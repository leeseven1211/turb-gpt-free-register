import type { TeamDecimalId, TeamMembersListResponse, TeamMembersQuery, TeamsApi } from './contracts';

export interface TeamMemberFilters {
  q: string;
  role: string;
  membershipState: string;
  linked: 'all' | 'linked' | 'unlinked';
}

export interface TeamMembersPageQuery {
  page: number;
  pageSize: number;
  filters: TeamMemberFilters;
}

export function readTeamMembers(
  api: Pick<TeamsApi, 'listMembers'>,
  teamId: TeamDecimalId,
  query: TeamMembersPageQuery,
  options: { includeFacets?: boolean; signal?: AbortSignal } = {},
): Promise<TeamMembersListResponse> {
  const { q, role, membershipState, linked } = query.filters;
  const wire: TeamMembersQuery = {
    page_size: query.pageSize,
    include_facets: options.includeFacets === false ? '0' : '1',
    ...(q ? { q } : {}),
    ...(role ? { role: role as NonNullable<TeamMembersQuery['role']> } : {}),
    membership_state: (membershipState || 'joined') as NonNullable<TeamMembersQuery['membership_state']>,
    linked,
    page: query.page,
  };
  return api.listMembers(teamId, wire, options.signal);
}

export function projectTeamMemberFacets(facets: Partial<NonNullable<TeamMembersListResponse['facets']>>) {
  const { membership_state: membershipState, ...otherFacets } = facets;
  return membershipState === undefined ? otherFacets : { ...otherFacets, membershipState };
}
