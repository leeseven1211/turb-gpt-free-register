// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { createTeamsApi, TeamApiError } from '../teams';
import type { TeamDTO, TeamListResponse, TeamsApi } from './contracts';
import { readTeamWorkspacePage, readUnfilteredTeamWorkspacePage } from './workspaceQueries';

const TEAM: TeamDTO = {
  id: '9007199254740993',
  workspace_id: 'ws-alpha',
  name: null,
  display_name: '研发 Team',
  manager_account: { id: '22', email: null, archived: false },
  role: 'owner',
  purchased_seats: null,
  planned_member_limit: 8,
  confirmed_member_count: null,
  pending_invite_count: null,
  processing_count: null,
  last_synced_at: null,
  last_sync_status: 'partial_success',
  revision: 3,
};

const PAGE: TeamListResponse = { items: [], total: 0, page: 1, page_size: 20, revision: 'teams:1' };
const EMPTY_FILTERS = { q: '', role: '', lastSyncStatus: '' };

function listResponse(page: TeamListResponse): Response {
  const raw = JSON.stringify({ ok: true, request_id: 'req-test', data: page }).replace(
    '"9007199254740993"',
    '9007199254740993',
  );
  return new Response(raw, { headers: { 'Content-Type': 'application/json' } });
}

afterEach(() => vi.unstubAllGlobals());

describe('Team 工作区查询适配', () => {
  it('保留列表 URL、信号与精确 ID，并转换实际页大小和分面字段', async () => {
    const role = [{ value: 'owner' as const, count: 14 }];
    const lastSyncStatus = [{ value: 'partial_success' as const, count: 7 }];
    const page: TeamListResponse = {
      items: [TEAM],
      total: 41,
      page: 2,
      page_size: 20,
      revision: 'teams:2',
      facets: { role, last_sync_status: lastSyncStatus },
    };
    const fetch = vi.fn<typeof globalThis.fetch>().mockResolvedValue(listResponse(page));
    vi.stubGlobal('fetch', fetch);
    const signal = new AbortController().signal;
    const result = await readTeamWorkspacePage(
      createTeamsApi(),
      {
        page: 2,
        pageSize: 50,
        filters: { q: '研发 & +/', role: 'owner', lastSyncStatus: 'partial_success' },
      },
      true,
      signal,
    );
    expect(fetch).toHaveBeenCalledTimes(1);
    const [url, init] = fetch.mock.calls[0]!;
    expect(url).toBe(
      '/api/teams?page_size=50&include_facets=1&q=%E7%A0%94%E5%8F%91+%26+%2B%2F&role=owner&last_sync_status=partial_success&page=2',
    );
    expect(init?.signal).toBe(signal);
    expect(init?.credentials).toBe('same-origin');
    expect(new Headers(init?.headers).get('Accept')).toBe('application/json');
    expect(result).toEqual({
      items: [TEAM],
      total: 41,
      page: 2,
      pageSize: 20,
      revision: 'teams:2',
      facets: { role, lastSyncStatus },
    });
  });

  it('安静刷新省略空筛选，无筛选读取保留参数顺序，空分面和缺失分面仍可区分', async () => {
    const fetch = vi
      .fn<typeof globalThis.fetch>()
      .mockResolvedValueOnce(listResponse(PAGE))
      .mockResolvedValueOnce(new Response(JSON.stringify({ ok: true, data: { ...PAGE, facets: {} } })));
    vi.stubGlobal('fetch', fetch);
    const api = createTeamsApi();
    const signal = new AbortController().signal;

    const main = await readTeamWorkspacePage(
      api,
      { page: 1, pageSize: 20, filters: EMPTY_FILTERS },
      false,
      signal,
    );
    const options = await readUnfilteredTeamWorkspacePage(api, { page: 1, pageSize: 50 }, signal);
    expect(fetch.mock.calls.map(([url]) => url)).toEqual([
      '/api/teams?page_size=20&include_facets=0&page=1',
      '/api/teams?page=1&page_size=50&include_facets=0',
    ]);
    expect(fetch.mock.calls[1]?.[1]?.signal).toBe(signal);
    expect(main.facets).toBeUndefined();
    expect(options.facets).toEqual({});
  });

  it('保留注入读取方法的接收者与原始取消异常', async () => {
    const aborted = new DOMException('已取消', 'AbortError');
    const api: Pick<TeamsApi, 'list'> = { list: vi.fn<TeamsApi['list']>().mockRejectedValue(aborted) };
    const signal = new AbortController().signal;

    await expect(
      readTeamWorkspacePage(api, { page: 1, pageSize: 20, filters: EMPTY_FILTERS }, true, signal),
    ).rejects.toBe(aborted);
    await expect(readUnfilteredTeamWorkspacePage(api, { page: 2, pageSize: 100 }, signal)).rejects.toBe(
      aborted,
    );
    expect(vi.mocked(api.list).mock.contexts).toEqual([api, api]);
    expect(api.list).toHaveBeenLastCalledWith({ page: 2, page_size: 100, include_facets: '0' }, signal);
  });

  it('保留服务端校验错误的 HTTP 状态、字段与请求编号', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            ok: false,
            request_id: 'req-invalid-role',
            error: { code: 'invalid_filter', field: 'role', message: '管理母号角色筛选无效' },
          }),
          { status: 422 },
        ),
      ),
    );
    const response = readTeamWorkspacePage(
      createTeamsApi(),
      {
        page: 1,
        pageSize: 20,
        filters: { ...EMPTY_FILTERS, role: 'unsupported' },
      },
      true,
    );
    await expect(response).rejects.toBeInstanceOf(TeamApiError);
    await expect(response).rejects.toMatchObject({
      status: 422,
      code: 'invalid_filter',
      field: 'role',
      message: '管理母号角色筛选无效',
      requestId: 'req-invalid-role',
    });
  });
});
