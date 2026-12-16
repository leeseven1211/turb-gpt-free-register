import { beforeEach, describe, expect, it } from 'vitest';
import { useLocalImport } from './useLocalImport';
import { ApiError } from '../../api/client';
import { deferred, fixture } from '../../../tests/support/email/testSupport';
beforeEach(() => Object.defineProperty(document, 'hidden', { configurable: true, value: false }));
describe('local import preview and receipt', () => {
  it('切到其他页面后仍通知已接收的导入，并保留批次有效期和待处理数量', async () => {
    const f = fixture(),
      write = deferred<unknown>();
    f.handlers.set('/api/outlook/import-preview', () => ({ new: 1, valid: 1, total_lines: 1 }));
    f.handlers.set('/api/outlook/import', () => write.promise);
    const owner = useLocalImport(f.api, f.deps);
    owner.setActive(true);
    owner.open('generic_api');
    owner.update({ text: 'raw====url', expiresAt: '2026-12-01T12:00:00+08:00' });
    await owner.preview();
    const submit = owner.submit();
    owner.setActive(false);
    write.resolve({ inserted: 1, parsed: 1, accepted_count: 1, pending_sync_count: 1 });
    await submit;
    const bodies = f.calls
      .filter((c) => c.path.includes('/outlook/import'))
      .map((c) => JSON.parse(String(c.options.body)));
    expect(bodies).toEqual([
      { source: 'generic_api', text: 'raw====url', expires_at: '2026-12-01T12:00:00+08:00' },
      { source: 'generic_api', text: 'raw====url', expires_at: '2026-12-01T12:00:00+08:00' },
    ]);
    expect(f.deps.notify).toHaveBeenCalledExactlyOnceWith(
      expect.stringContaining('已接收 1'),
      expect.objectContaining({ tone: 'success', details: expect.stringContaining('处理中 1') }),
    );
    owner.dispose();
  });
  it('部分导入只发一条警告，保留跳过数量和无效行原因', async () => {
    const f = fixture();
    f.handlers.set('/api/outlook/import-preview', () => ({ new: 1 }));
    f.handlers.set('/api/outlook/import', () => ({
      accepted_count: 1,
      parsed: 3,
      skipped: 1,
      invalid: 1,
      extra_fields: 2,
      invalid_rows: [{ line: 3, reason: '缺少必需字段' }],
    }));
    const owner = useLocalImport(f.api, f.deps);
    owner.setActive(true);
    owner.open('outlook');
    owner.update({ text: '三行邮箱素材' });
    await owner.submit();
    expect(f.deps.notify).toHaveBeenCalledExactlyOnceWith(
      expect.stringMatching(/已接收 1.*跳过 1/),
      expect.objectContaining({
        tone: 'warning',
        details: expect.stringMatching(/解析 3 行.*无效 1 行.*多余字段 2 个\n第 3 行：缺少必需字段/),
      }),
    );
    owner.dispose();
  });
  it('cannot submit an old preview after source/draft changes and does not leak expiry', async () => {
    const f = fixture(),
      old = deferred<unknown>();
    f.handlers.set('/api/outlook/import-preview', () => old.promise);
    const owner = useLocalImport(f.api, f.deps);
    owner.setActive(true);
    owner.open('generic_api');
    owner.update({ text: 'old----url', expiresAt: '2026-12-01T12:00:00Z' });
    const read = owner.preview();
    owner.update({ source: 'email_butler', text: 'owned@example.test' });
    old.resolve({ new: 1 });
    await read;
    expect(owner.state.preview).toBeNull();
    f.handlers.set('/api/outlook/import-preview', () => ({ new: 1 }));
    f.handlers.set('/api/outlook/import', () => ({ inserted: 1 }));
    await owner.submit();
    expect(JSON.parse(String(f.calls.at(-1)!.options.body))).toEqual({
      source: 'email_butler',
      text: 'owned@example.test',
    });
    owner.dispose();
  });
  it('响应丢失时只在通知中给出核对指引，保留草稿且不会自动重发', async () => {
    const f = fixture();
    f.handlers.set('/api/outlook/import-preview', () => ({ new: 1 }));
    f.handlers.set('/api/outlook/import', () => {
      throw new Error('响应丢失');
    });
    const owner = useLocalImport(f.api, f.deps);
    owner.setActive(true);
    owner.open('outlook');
    owner.update({ text: 'email----password----client----refresh' });
    await owner.submit();
    owner.setActive(false);
    owner.setActive(true);
    expect(f.calls.filter((c) => c.path === '/api/outlook/import')).toHaveLength(1);
    expect(f.deps.notify).toHaveBeenCalledExactlyOnceWith(
      expect.stringContaining('未确认'),
      expect.objectContaining({ tone: 'error', details: expect.stringMatching(/响应丢失.*核对库存/) }),
    );
    expect(owner.state.error).toBe('');
    expect(owner.state.text).toContain('password');
    owner.dispose();
  });
  it('keeps all original resource formats and uses only local preview/import endpoints', async () => {
    for (const [source, text] of [
      ['outlook', 'user@example.test====password====client====refresh'],
      ['generic_api', 'user@example.test----https://fixture.test/code'],
      ['email_butler', 'owned+original@icloud.com'],
    ] as const) {
      const f = fixture();
      f.handlers.set('/api/outlook/import-preview', () => ({ new: 1 }));
      f.handlers.set('/api/outlook/import', () => ({ inserted: 1 }));
      const owner = useLocalImport(f.api, f.deps);
      owner.setActive(true);
      owner.open(source);
      owner.update({ text });
      await owner.submit();
      expect(f.calls.map((call) => call.path)).toEqual([
        '/api/outlook/import-preview',
        '/api/outlook/import',
      ]);
      expect(f.calls.map((call) => JSON.parse(String(call.options.body)))).toEqual([
        { source, text },
        { source, text },
      ]);
      owner.dispose();
    }
  });
  it('预览无新增时给出表单提示，提交后立即告知结果，刷新失败另发警告', async () => {
    const f = fixture();
    let fresh = 0;
    f.handlers.set('/api/outlook/import-preview', () => ({ new: fresh }));
    f.handlers.set('/api/outlook/import', () => ({ accepted_count: 1, inserted: 1, parsed: 1 }));
    const refreshStarted = deferred<void>(),
      refresh = deferred<void>();
    f.deps.onInventoryChanged = () => {
      refreshStarted.resolve();
      return refresh.promise;
    };
    const owner = useLocalImport(f.api, f.deps);
    owner.setActive(true);
    owner.open('outlook');
    owner.update({ text: 'fixture----password----client----refresh' });
    await owner.submit();
    expect(f.calls.some((call) => call.path === '/api/outlook/import')).toBe(false);
    expect(owner.state.error).toContain('没有可新增');
    expect(f.deps.notify).not.toHaveBeenCalled();
    fresh = 1;
    owner.update({ text: 'fixture----password----client----refresh' });
    const submit = owner.submit();
    await refreshStarted.promise;
    expect(f.deps.notify).toHaveBeenCalledExactlyOnceWith(
      expect.stringContaining('已接收 1'),
      expect.objectContaining({ tone: 'success' }),
    );
    refresh.reject(new Error('display failed'));
    await submit;
    expect(f.deps.notify).toHaveBeenCalledTimes(2);
    expect(f.deps.notify).toHaveBeenLastCalledWith(
      expect.stringContaining('刷新失败'),
      expect.objectContaining({ tone: 'warning', details: 'display failed' }),
    );
    expect(owner.state.open).toBe(true);
    expect(owner.state.text).toBe('');
    owner.dispose();
  });
  it('只在通知中显示服务端拒绝原因并保留原素材', async () => {
    const f = fixture();
    f.handlers.set('/api/outlook/import-preview', () => ({ new: 1 }));
    f.handlers.set('/api/outlook/import', () => {
      throw new ApiError('当前来源不允许导入', 403, 'permission_denied');
    });
    const owner = useLocalImport(f.api, f.deps);
    owner.setActive(true);
    owner.open('outlook');
    owner.update({ text: 'original----password----client----refresh' });
    await owner.submit();
    expect(f.deps.notify).toHaveBeenCalledExactlyOnceWith(
      expect.stringContaining('导入被拒绝'),
      expect.objectContaining({
        tone: 'error',
        details: expect.stringMatching(/当前来源不允许导入.*已保留原素材/),
      }),
    );
    expect(owner.state.error).toBe('');
    expect(owner.state.text).toContain('original');
    owner.setActive(false);
    owner.setActive(true);
    expect(f.calls.filter((call) => call.path === '/api/outlook/import')).toHaveLength(1);
    owner.dispose();
  });
});
