import { afterEach, describe, expect, it, vi } from 'vitest';
import { createEmailApi } from './email';

afterEach(() => vi.unstubAllGlobals());
describe('email existing HTTP contracts', () => {
  it('uses the injected sender for accepted commands and projects final email identities', async () => {
    const send = vi
      .fn()
      .mockResolvedValueOnce({ ok: true, accepted: true, command_id: '91' })
      .mockResolvedValueOnce({
        ok: true,
        status: 'partial_success',
        items: [
          { key: 'outlook:a@test', status: 'updated', data: { source: 'outlook', email: 'a@test' } },
          { key: 'email_butler:b@test', status: 'skipped', reason: 'protected' },
        ],
      });
    const result = await createEmailApi(send).bulkStatus({
      items: [
        { source: 'outlook', email: 'a@test' },
        { source: 'email_butler', email: 'b@test' },
      ],
      status: 'disabled',
      source: 'all',
      note: 'test',
    });
    expect(result).toMatchObject({
      updated: [{ source: 'outlook', email: 'a@test' }],
      updated_count: 1,
      skipped: [{ source: 'email_butler', email: 'b@test', reason: 'protected' }],
    });
    expect(send.mock.calls[1]![0]).toBe('/api/bulk-mutations/91');
  });
  it('preserves a numeric bigint command identity from the actual accepted HTTP body', async () => {
    const fetch = vi
      .fn()
      .mockResolvedValueOnce(
        new Response('{"ok":true,"accepted":true,"command_id":9007199254740993,"task_id":9007199254740995}', {
          status: 202,
          headers: { 'Content-Type': 'application/json' },
        }),
      )
      .mockResolvedValueOnce(
        new Response(
          '{"ok":true,"command_id":9007199254740993,"status":"success","items":[{"key":"outlook:a@test","status":"updated"}]}',
          { headers: { 'Content-Type': 'application/json' } },
        ),
      );
    vi.stubGlobal('fetch', fetch);
    const result = await createEmailApi().bulkDelete({
      items: [{ source: 'outlook', email: 'a@test' }],
      source: 'all',
    });
    expect(result).toMatchObject({ deleted_count: 1, deleted: [{ source: 'outlook', email: 'a@test' }] });
    expect(fetch.mock.calls[1]![0]).toBe('/api/bulk-mutations/9007199254740993');
  });
  it('库存请求保留筛选条件和取消信号', async () => {
    const send = vi.fn(async (_path: string, _options?: RequestInit) => ({ items: [], total: 0 })),
      api = createEmailApi(send);
    const signal = new AbortController().signal;
    await api.inventory(
      {
        page: 2,
        pageSize: 20,
        filters: { source: 'all', q: '邮箱 +', status: 'used', usedDate: '2026-11-16', usage: '' },
      },
      signal,
    );
    const first = new URL(send.mock.calls[0]![0], 'http://fixture');
    expect(Object.fromEntries(first.searchParams)).toEqual({
      paged: '1',
      page: '2',
      page_size: '20',
      source: 'all',
      q: '邮箱 +',
      status: 'used',
      used_date: '2026-11-16',
      usage: '',
    });
    expect(send.mock.calls[0]![1]).toEqual({ signal });
  });
  it.each(['bound', 'used_unbound'])('preserves inventory usage filter %s', async (usage) => {
    const send = vi.fn(async (_path: string, _options?: RequestInit) => ({ items: [], total: 0 }));
    await createEmailApi(send).inventory({
      page: 1,
      pageSize: 20,
      filters: { source: 'all', q: '', status: '', usedDate: '', usage },
    });
    expect(new URL(send.mock.calls[0]![0], 'http://fixture').searchParams.get('usage')).toBe(usage);
  });
  it('库存 API 转换总数并保留原行序和分面', async () => {
    const items = [
      { source: 'outlook', email: 'later@example.test' },
      { source: 'generic_api', email: 'earlier@example.test' },
    ];
    const facets = { source: [{ value: 'outlook', count: 15 }] };
    const api = createEmailApi(
      vi
        .fn()
        .mockResolvedValueOnce({ items, total: '17', facets, page: 1, page_size: 20 })
        .mockResolvedValueOnce({ total: -1 }),
    );
    const query = {
      page: 1,
      pageSize: 20,
      filters: { source: 'all', q: '', status: '', usedDate: '', usage: '' },
    };
    expect(await api.inventory(query)).toEqual({ items, total: 17, facets });
    expect(await api.inventory(query)).toEqual({ items: [], total: 0, facets: {} });
  });
  it('never changes source-specific imports or original request identities', async () => {
    const send = vi.fn(async (_path: string, _options?: RequestInit) => ({ ok: true })),
      api = createEmailApi(send);
    await api.localPreview({
      source: 'generic_api',
      text: 'raw====url',
      expires_at: '2026-12-01T12:00:00+08:00',
    });
    await api.localImport({ source: 'email_butler', text: 'original@example.test' });
    await api.createBatch({ request_id: 'original', preview_token: 'preview' });
    await api.retryBatch('batch/one', { request_id: 'original', preview_token: 'preview' });
    await api.cancelBatch('batch/one');
    expect(send.mock.calls.map((call) => call[0])).toEqual([
      '/api/outlook/import-preview',
      '/api/outlook/import',
      '/api/email-butler/imports',
      '/api/email-butler/imports/batch%2Fone/retry',
      '/api/email-butler/imports/batch%2Fone/cancel',
    ]);
    expect(JSON.parse(String(send.mock.calls[0]![1]!.body))).toEqual({
      source: 'generic_api',
      text: 'raw====url',
      expires_at: '2026-12-01T12:00:00+08:00',
    });
    expect(JSON.parse(String(send.mock.calls[1]![1]!.body))).toEqual({
      source: 'email_butler',
      text: 'original@example.test',
    });
    expect(send.mock.calls[4]![1]).toEqual({ method: 'POST' });
  });
  it('copies secrets only on explicit identity-bound calls', async () => {
    const send = vi.fn(async (_path: string, _options?: RequestInit) => ({ value: 'secret' })),
      api = createEmailApi(send);
    await api.secret({ source: 'outlook', email: 'a+b@example.test' });
    await api.secrets([{ source: 'email_butler', email: 'same@example.test' }]);
    expect(send.mock.calls[0]![0]).toContain('email=a%2Bb%40example.test');
    expect(JSON.parse(String(send.mock.calls[1]![1]!.body))).toEqual({
      items: [{ source: 'email_butler', email: 'same@example.test' }],
      field: 'copy_line',
    });
  });
  it('读取库存响应保留邮箱与关联账号的大整数标识', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(
        async () =>
          new Response(
            '{"items":[{"id":9007199254740993,"source":"outlook","email":"fixture@example.test","registered_account_id":9007199254740997}],"total":1}',
            { headers: { 'Content-Type': 'application/json' } },
          ),
      ),
    );
    const rows = await createEmailApi().inventory({
      page: 1,
      pageSize: 20,
      filters: { source: 'all', q: '', status: '', usedDate: '', usage: '' },
    });
    expect(rows.items[0]).toMatchObject({
      id: '9007199254740993',
      registered_account_id: '9007199254740997',
    });
  });
});
