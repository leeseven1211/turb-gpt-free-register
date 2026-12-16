import { afterEach, expect, it, vi } from 'vitest';
import { createTeamsApi, TeamApiError } from '../teams';
import { projectTeamMemberFacets, readTeamMembers } from './memberRead';
import type { TeamsApi } from './contracts';

const teamId = '9007199254740993';
const query = {
  page: 2,
  pageSize: 50,
  filters: { q: '示例 邮箱', role: 'admin', membershipState: 'left', linked: 'linked' as const },
};

afterEach(() => vi.unstubAllGlobals());

it('成员读取保留原字段顺序、注入客户端与取消信号，并精确解析 ID', async () => {
  const api = createTeamsApi();
  const injected: Pick<TeamsApi, 'listMembers'> = {
    listMembers(...args) {
      expect(this).toBe(injected);
      return api.listMembers(...args);
    },
  };
  const controller = new AbortController();
  const wire = JSON.stringify({
    ok: true,
    data: {
      items: [{ id: '9007199254740995' }],
      total: 75,
      page: 2,
      page_size: 50,
      revision: 'members:2',
      facets: { membership_state: [{ value: 'left', count: 75 }] },
    },
  }).replace('"9007199254740995"', '9007199254740995');
  const fetch = vi.fn().mockResolvedValue(new Response(wire));
  vi.stubGlobal('fetch', fetch);

  const result = await readTeamMembers(injected, teamId, query, { signal: controller.signal });
  expect(fetch.mock.calls[0]![0]).toBe(
    `/api/teams/${teamId}/members?page_size=50&include_facets=1&q=%E7%A4%BA%E4%BE%8B+%E9%82%AE%E7%AE%B1&role=admin&membership_state=left&linked=linked&page=2`,
  );
  expect(fetch.mock.calls[0]![1]).toMatchObject({ signal: controller.signal, credentials: 'same-origin' });
  expect(result).toMatchObject({
    items: [{ id: '9007199254740995' }],
    page: 2,
    page_size: 50,
    total: 75,
    revision: 'members:2',
  });
  expect(projectTeamMemberFacets(result.facets!)).toEqual({
    membershipState: [{ value: 'left', count: 75 }],
  });
  expect(result.facets).toHaveProperty('membership_state');
});

it('省略空关键词和角色，仍发送已有默认筛选和值为 0 的分面开关', async () => {
  const fetch = vi.fn().mockResolvedValue(new Response('{"ok":true,"data":{"items":[],"total":0}}'));
  vi.stubGlobal('fetch', fetch);
  await readTeamMembers(
    createTeamsApi(),
    teamId,
    {
      page: 1,
      pageSize: 20,
      filters: { q: '', role: '', membershipState: '', linked: 'all' },
    },
    { includeFacets: false },
  );
  expect(fetch.mock.calls[0]![0]).toBe(
    `/api/teams/${teamId}/members?page_size=20&include_facets=0&membership_state=joined&linked=all&page=1`,
  );
  expect(projectTeamMemberFacets({})).toEqual({});
});

it('原 HTTP 错误类型、字段、回执标识及取消异常直接返回给调用方', async () => {
  const aborted = new DOMException('请求取消', 'AbortError');
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          ok: false,
          request_id: 'failed-member',
          error: { code: 'invalid_query', field: 'membership_state', message: '成员状态无效' },
        }),
        { status: 422 },
      ),
    )
    .mockRejectedValueOnce(aborted);
  vi.stubGlobal('fetch', fetch);
  const api = createTeamsApi();

  const result = readTeamMembers(api, teamId, query);
  await expect(result).rejects.toBeInstanceOf(TeamApiError);
  await expect(result).rejects.toMatchObject({
    status: 422,
    field: 'membership_state',
    requestId: 'failed-member',
    message: '成员状态无效',
  });
  await expect(readTeamMembers(api, teamId, query)).rejects.toBe(aborted);
});
