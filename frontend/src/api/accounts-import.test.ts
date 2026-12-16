import { afterEach, expect, it, vi } from 'vitest';
import { createAccountsApi } from './accounts';
import { realAdapter } from '../../tests/support/accounts/uiTestSupport';

afterEach(() => vi.unstubAllGlobals());

it('使用账号导入接口提交原始文本并返回服务端行结果', async () => {
  const fetch = vi.fn().mockResolvedValue(
    new Response(
      JSON.stringify({
        ok: true,
        imported_count: 1,
        duplicate_count: 0,
        invalid_count: 0,
        rows: [{ line: 1, status: 'imported', reason: '' }],
      }),
      { headers: { 'Content-Type': 'application/json' } },
    ),
  );
  vi.stubGlobal('fetch', fetch);
  const result = await createAccountsApi(realAdapter()).importAccounts!('a@example.test----pw----key');
  expect(result.imported_count).toBe(1);
  expect(fetch).toHaveBeenCalledWith(
    '/api/accounts/import',
    expect.objectContaining({
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: 'a@example.test----pw----key' }),
    }),
  );
});
