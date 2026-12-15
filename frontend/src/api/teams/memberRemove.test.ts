// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { createTeamsApi } from '../teams';

const TEAM_ID = '9007199254740993';
const MEMBER_ID = '1844674407370955161';
const OTHER_ID = '9223372036854775807';
const RECEIPT = {
  accepted: true,
  reused: false,
  team_id: TEAM_ID,
  task_id: MEMBER_ID,
  run_id: OTHER_ID,
  status: 'queued',
};

function response(data: unknown, status = 202): Response {
  return new Response(JSON.stringify({ ok: true, data }), { status });
}

function key(mock: ReturnType<typeof vi.fn>, index: number): string {
  return new Headers((mock.mock.calls[index]![1] as RequestInit).headers).get('Idempotency-Key') || '';
}

afterEach(() => {
  vi.unstubAllGlobals();
  sessionStorage.clear();
});

describe('母号移出 Team 成员 API', () => {
  it('发送精确成员 ID 并去重，网络重发复用原幂等键', async () => {
    const fetch = vi
      .fn()
      .mockRejectedValueOnce(new TypeError('Failed to fetch'))
      .mockResolvedValueOnce(response(RECEIPT));
    vi.stubGlobal('fetch', fetch);
    const api = createTeamsApi();
    const payload = { member_ids: [MEMBER_ID, OTHER_ID, MEMBER_ID] };

    await expect(api.removeMembers(TEAM_ID, payload)).rejects.toThrow('Failed to fetch');
    expect(await api.removeMembers(TEAM_ID, payload)).toEqual(RECEIPT);
    expect(fetch.mock.calls[1]![0]).toBe(`/api/teams/${TEAM_ID}/members/remove`);
    const request = fetch.mock.calls[1]![1] as RequestInit;
    expect(request.method).toBe('POST');
    expect(JSON.parse(request.body as string)).toEqual({ member_ids: [MEMBER_ID, OTHER_ID] });
    expect(key(fetch, 0).length).toBeGreaterThanOrEqual(16);
    expect(key(fetch, 0)).toBe(key(fetch, 1));
  });

  it('显式幂等键与取消信号按契约发送', async () => {
    const fetch = vi.fn().mockResolvedValue(response(RECEIPT));
    vi.stubGlobal('fetch', fetch);
    const controller = new AbortController();
    const payload = { member_ids: [MEMBER_ID], idempotency_key: 'member-remove-explicit-123456' };

    await createTeamsApi().removeMembers(TEAM_ID, payload, controller.signal);
    expect(key(fetch, 0)).toBe(payload.idempotency_key);
    const request = fetch.mock.calls[0]![1] as RequestInit;
    expect(request.signal).toBe(controller.signal);
    expect(JSON.parse(request.body as string)).toEqual(payload);
  });

  it('发送前拒绝超范围成员 ID，不向后端发请求', () => {
    const fetch = vi.fn();
    vi.stubGlobal('fetch', fetch);

    expect(() => createTeamsApi().removeMembers(TEAM_ID, { member_ids: ['9223372036854775808'] })).toThrow(
      '成员 ID格式无效',
    );
    expect(fetch).not.toHaveBeenCalled();
  });
});
