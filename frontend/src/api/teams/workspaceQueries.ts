import type { TeamListQuery, TeamListResponse, TeamsApi } from './contracts';

export interface TeamWorkspaceFilters {
  q: string;
  role: string;
  lastSyncStatus: string;
}

export interface TeamWorkspaceQuery {
  page: number;
  pageSize: number;
  filters: TeamWorkspaceFilters;
}

type WireFacets = NonNullable<TeamListResponse['facets']>;
export interface TeamWorkspaceFacets {
  role?: WireFacets['role'];
  lastSyncStatus?: WireFacets['last_sync_status'];
}

function workspacePage({ page_size, facets, ...page }: TeamListResponse) {
  if (!facets) return { ...page, pageSize: page_size, facets };
  const { last_sync_status, ...otherFacets } = facets;
  const projected: TeamWorkspaceFacets = Object.hasOwn(facets, 'last_sync_status')
    ? { ...otherFacets, lastSyncStatus: last_sync_status }
    : otherFacets;
  return { ...page, pageSize: page_size, facets: projected };
}

export async function readTeamWorkspacePage(
  api: Pick<TeamsApi, 'list'>,
  query: TeamWorkspaceQuery,
  includeFacets: boolean,
  signal?: AbortSignal,
) {
  const { q, role, lastSyncStatus } = query.filters;
  const response = await api.list(
    {
      page_size: query.pageSize,
      include_facets: includeFacets ? '1' : '0',
      ...(q ? { q } : {}),
      ...(role ? { role: role as TeamListQuery['role'] } : {}),
      ...(lastSyncStatus ? { last_sync_status: lastSyncStatus as TeamListQuery['last_sync_status'] } : {}),
      page: query.page,
    },
    signal,
  );
  return workspacePage(response);
}

export async function readUnfilteredTeamWorkspacePage(
  api: Pick<TeamsApi, 'list'>,
  query: Pick<TeamWorkspaceQuery, 'page' | 'pageSize'>,
  signal?: AbortSignal,
) {
  const response = await api.list(
    { page: query.page, page_size: query.pageSize, include_facets: '0' },
    signal,
  );
  return workspacePage(response);
}
