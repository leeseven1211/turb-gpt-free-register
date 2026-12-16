import { afterEach, expect, it, vi } from 'vitest';
import type { components } from './teams-schema';

vi.mock('../features/teams/contracts', () => {
  throw new Error('Team API 不应加载页面契约模块');
});

afterEach(() => vi.unstubAllGlobals());

it('页面契约不可用时仍能通过原 API 入口独立读取工作区', async () => {
  const page: components['schemas']['TeamList'] = {
    items: [],
    total: 0,
    page: 1,
    page_size: 20,
    revision: 'teams:boundary',
  };
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ ok: true, request_id: 'boundary-test', data: page }), {
        headers: { 'Content-Type': 'application/json' },
      }),
    ),
  );

  const { createTeamsApi } = await import('./teams');
  expect(await createTeamsApi().list({ page: 1, page_size: 20 })).toEqual(page);
});
