import type { JoinRequestItemsResponse, TeamDecimalId, TeamsApi } from './contracts';

interface TeamJoinReceiptPageQuery {
  page: number;
  pageSize: number;
}

export type TeamJoinReceiptPage = Omit<JoinRequestItemsResponse, 'page_size'> & {
  pageSize: number;
};

export async function readTeamJoinReceiptPage(
  api: Pick<TeamsApi, 'getJoinRequest'>,
  teamId: TeamDecimalId,
  requestId: TeamDecimalId,
  query: TeamJoinReceiptPageQuery,
  signal?: AbortSignal,
): Promise<TeamJoinReceiptPage> {
  const { page_size: pageSize, ...receipt } = await api.getJoinRequest(
    teamId,
    requestId,
    {
      page: query.page,
      page_size: query.pageSize,
    },
    signal,
  );
  return { ...receipt, pageSize };
}
