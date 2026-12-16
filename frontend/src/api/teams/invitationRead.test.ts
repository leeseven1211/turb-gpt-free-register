import { afterEach, expect, it, vi } from 'vitest';
import { createTeamsApi, TeamApiError } from '../teams';
import type { JoinRequestItemsResponse, TeamInvitationsListResponse } from './contracts';
import {
  projectTeamInvitationFacets,
  readTeamInvitations,
  readTrackedTeamJoinRequest,
} from './invitationRead';

vi.mock('../../features/teams/contracts', () => {
  throw new Error('Team API 不应加载邀请页面契约');
});

const teamId = '9007199254740993';
const requestId = '9007199254740995';
const emptyFilters = {
  q: '',
  invitationState: '',
  membershipState: '',
  executionStatus: '',
  stage: '',
  joinRequestId: '',
};
const invitationPage: TeamInvitationsListResponse = {
  items: [],
  total: 0,
  page: 2,
  page_size: 50,
  revision: 'invitations:1',
  facets: {
    invitation_state: [{ value: 'pending', count: 7 }],
    membership_state: [{ value: 'unconfirmed', count: 6 }],
    execution_status: [{ value: 'waiting', count: 5 }],
    stage: [{ value: 'member_auth', count: 4 }],
  },
};
const receiptPage: JoinRequestItemsResponse = {
  request: {
    id: requestId,
    team_id: teamId,
    operation: 'join',
    accepted: true,
    reused: false,
    status: 'preparing',
    waiting_reason_code: null,
    selection_id: null,
    selection_revision: null,
    batch_id: '9007199254740997',
    task_id: '9007199254740999',
    run_id: '9007199254741001',
    created_at: '2026-12-12T00:00:00Z',
    counts: {
      requested_count: 1,
      unique_count: 1,
      duplicate_count: 0,
      pending_count: 1,
      accepted_count: 0,
      reused_count: 0,
      skipped_count: 0,
      failed_count: 0,
    },
    capacity: {
      basis: 'purchased_seats',
      purchased_seats: 10,
      planned_member_limit: null,
      effective_limit: 10,
      occupied_count: 2,
      available_count: 8,
      additional_required: 1,
      can_submit: true,
      blocking_reason_code: null,
    },
    items_url: `/api/teams/${teamId}/join-requests/${requestId}`,
  },
  items: [],
  total: 0,
  page: 1,
  page_size: 1,
  revision: 'receipt:1',
};
function success(data: unknown): Response {
  return new Response(JSON.stringify({ ok: true, data }));
}

afterEach(() => vi.unstubAllGlobals());

it('邀请查询保持原筛选顺序和编码，保留响应并以领域字段显示分面', async () => {
  const fetchMock = vi
    .fn<typeof fetch>()
    .mockResolvedValueOnce(success(invitationPage))
    .mockResolvedValueOnce(
      success({ items: [], total: 0, page: 1, page_size: 20, revision: 'invitations:2' }),
    );
  vi.stubGlobal('fetch', fetchMock);
  const api = createTeamsApi();
  const { signal } = new AbortController();

  const result = await readTeamInvitations(
    api,
    teamId,
    {
      page: 2,
      pageSize: 50,
      filters: {
        q: '测试+@example.test',
        invitationState: 'pending',
        membershipState: 'unconfirmed',
        executionStatus: 'waiting',
        stage: 'member_auth',
        joinRequestId: requestId,
      },
    },
    {},
    signal,
  );
  await readTeamInvitations(
    api,
    teamId,
    { page: 1, pageSize: 20, filters: emptyFilters },
    { includeFacets: false },
    signal,
  );

  expect(fetchMock.mock.calls.map(([path]) => path)).toEqual([
    `/api/teams/${teamId}/invitations?page_size=50&include_facets=1&q=%E6%B5%8B%E8%AF%95%2B%40example.test&invitation_state=pending&membership_state=unconfirmed&execution_status=waiting&stage=member_auth&join_request_id=${requestId}&page=2`,
    `/api/teams/${teamId}/invitations?page_size=20&include_facets=0&page=1`,
  ]);
  for (const [, init] of fetchMock.mock.calls) {
    expect(init?.method ?? 'GET').toBe('GET');
    expect(init?.signal).toBe(signal);
    expect(init?.credentials).toBe('same-origin');
    expect(new Headers(init?.headers).get('Accept')).toBe('application/json');
  }
  expect(result).toEqual(invitationPage);
  expect(projectTeamInvitationFacets(result.facets)).toEqual({
    invitationState: [{ value: 'pending', count: 7 }],
    membershipState: [{ value: 'unconfirmed', count: 6 }],
    executionStatus: [{ value: 'waiting', count: 5 }],
    stage: [{ value: 'member_auth', count: 4 }],
  });
  expect(projectTeamInvitationFacets(undefined)).toBeUndefined();
  const empty = {} as NonNullable<TeamInvitationsListResponse['facets']>;
  expect(projectTeamInvitationFacets(empty)).toBeUndefined();
  const partial = { stage: [{ value: 'member_auth', count: 0 }] } as NonNullable<
    TeamInvitationsListResponse['facets']
  >;
  expect(projectTeamInvitationFacets(partial)).toEqual({ stage: partial.stage });
  const extended = { ...partial, custom: [{ value: 'extension', count: 2 }] };
  expect(projectTeamInvitationFacets(extended)).toEqual(extended);
});

it('追踪回执固定第 1 页 1 条，保留大 ID、响应和同一个取消信号', async () => {
  const cancellation = new DOMException('已取消', 'AbortError');
  const fetchMock = vi
    .fn<typeof fetch>()
    .mockResolvedValueOnce(success(receiptPage))
    .mockRejectedValueOnce(cancellation);
  vi.stubGlobal('fetch', fetchMock);
  const { signal } = new AbortController();
  const api = createTeamsApi();

  await expect(readTrackedTeamJoinRequest(api, teamId, requestId, signal)).resolves.toEqual(receiptPage);
  await expect(readTrackedTeamJoinRequest(api, teamId, requestId, signal)).rejects.toBe(cancellation);
  expect(fetchMock.mock.calls.map(([path]) => path)).toEqual([
    `/api/teams/${teamId}/join-requests/${requestId}?page=1&page_size=1`,
    `/api/teams/${teamId}/join-requests/${requestId}?page=1&page_size=1`,
  ]);
  for (const [, init] of fetchMock.mock.calls) {
    expect(init?.method ?? 'GET').toBe('GET');
    expect(init?.signal).toBe(signal);
  }
});

it('保持邀请查询原有字段错误及请求 ID', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof fetch>().mockResolvedValue(
      new Response(
        JSON.stringify({
          ok: false,
          request_id: 'invalid-filter',
          error: {
            code: 'invalid_query',
            message: '筛选值不受支持',
            field: 'stage',
            details: { allowed: ['member_auth'] },
            retryable: false,
          },
        }),
        { status: 422 },
      ),
    ),
  );
  const result = readTeamInvitations(
    createTeamsApi(),
    teamId,
    {
      page: 1,
      pageSize: 20,
      filters: { ...emptyFilters, stage: 'legacy_stage' },
    },
    { includeFacets: true },
  );

  await expect(result).rejects.toBeInstanceOf(TeamApiError);
  await expect(result).rejects.toMatchObject({
    status: 422,
    code: 'invalid_query',
    field: 'stage',
    message: '筛选值不受支持',
    requestId: 'invalid-filter',
    details: { allowed: ['member_auth'] },
    retryable: false,
  });
});
