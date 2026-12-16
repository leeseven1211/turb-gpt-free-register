import type { TeamCandidatesListResponse, TeamDecimalId, TeamsApi } from './contracts';

export interface TeamCandidateQuery {
  page: number;
  pageSize: number;
  filters: {
    q: string;
    scopeUnassignedOnly: boolean;
    includeArchived: boolean;
    hasAccessToken: boolean;
    hasPassword: boolean;
    totpEnabled: boolean;
  };
}

export function readTeamCandidatePage(
  api: Pick<TeamsApi, 'listCandidates'>,
  teamId: TeamDecimalId,
  query: TeamCandidateQuery,
  signal: AbortSignal,
): Promise<Pick<TeamCandidatesListResponse, 'items' | 'total'>> {
  const { q, scopeUnassignedOnly, includeArchived, hasAccessToken, hasPassword, totpEnabled } = query.filters;
  // 候选弹窗沿用服务端默认值，省略 include_facets。
  return api.listCandidates(
    teamId,
    {
      page_size: query.pageSize,
      ...(q ? { q } : {}),
      scope: scopeUnassignedOnly ? 'unassigned' : 'all',
      archived: includeArchived ? 'all' : '0',
      ...(hasAccessToken ? { has_access_token: 'true' } : {}),
      ...(hasPassword ? { has_password: 'true' } : {}),
      ...(totpEnabled ? { totp_enabled: 'true' } : {}),
      page: query.page,
    },
    signal,
  );
}
