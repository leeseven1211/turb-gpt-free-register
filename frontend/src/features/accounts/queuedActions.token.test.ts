import { describe, expect, it } from 'vitest';
import {
  context,
  body as requestBody,
  fetchMock,
  json,
  messages,
  receipt,
  setup,
} from './queuedActionsTestSupport';
import { deferred } from '../../../tests/support/accounts/uiTestSupport';

describe('token refresh', () => {
  it('freezes IDs before config read and blocks repeated submit throughout the config promise', async () => {
    const config = deferred<unknown>(),
      input = context();
    fetchMock.mockResolvedValue(
      json(receipt({ started: [{ task_id: 71, run_id: 72, email: 'seven@test' }] }), 202),
    );
    const h = setup({ readConfig: () => config.promise });
    const first = h.actions.invoke('refreshSelectedToken', input);
    input.accountIds = ['99'];
    await h.actions.invoke('refreshSelectedToken', context(['99']));
    expect(h.q.readConfig).toHaveBeenCalledTimes(1);
    expect(h.actions.isPending('refreshSelectedToken', context())).toBe(true);
    expect(h.deps.beginBusy).toHaveBeenCalledWith('refreshSelectedToken', null, '读取配置…');
    expect(fetchMock).not.toHaveBeenCalled();
    config.resolve([
      { key: 'ACCOUNT_AT_REFRESH_DRIVER', value: 'browser_roxy' },
      { key: 'ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED', value: true },
    ]);
    await first;
    expect(requestBody()).toEqual({ account_ids: [7, 11] });
    expect(fetchMock.mock.calls[0]![0]).toBe('/api/accounts/refresh-token-bulk');
    expect(h.deps.confirm.mock.calls[0]![0]).toContain('Roxy 指纹浏览器重新登录');
    expect(h.deps.confirm.mock.calls[0]![0]).toContain('HAR');
    expect(h.deps.confirm.mock.calls[0]![0]).toContain('并发线程数：50');
    expect(h.q.openTasks).toHaveBeenCalledWith({ filters: { type: 'token_refresh', target: '' } });
    expect(h.q.openAccountTaskLog).not.toHaveBeenCalled();
    expect(h.q.openLiveLog).not.toHaveBeenCalled();
    expect(h.restore).toHaveBeenCalledTimes(1);
  });
  it.each([
    ['v1', 'False', false],
    ['v2', false, false],
    ['v3', 'true', true],
    ['unknown', true, true],
  ])(
    'uses one protocol description and ignores retired version %s for copy only',
    async (version, debug, hasDebug) => {
      fetchMock.mockResolvedValue(json(receipt({ started: [] }), 202));
      const h = setup({
        readConfig: async () => [
          { key: 'ACCOUNT_AT_REFRESH_DRIVER', value: 'protocol' },
          { key: 'OPENAI_PROTOCOL_VERSION', value: version },
          { key: 'ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED', value: debug },
        ],
      });
      await h.actions.invoke('account-refresh-token', context(['7']));
      const confirmation = h.deps.confirm.mock.calls[0]![0];
      expect(confirmation).toContain('使用协议刷新');
      expect(confirmation).toContain('先复用该账号有效的登录会话');
      expect(confirmation).not.toMatch(/协议刷新（v[123]）/);
      expect(confirmation).toContain('密码、2FA 或邮箱验证');
      expect(confirmation.includes('HAR')).toBe(hasDebug);
      expect(confirmation).not.toContain('并发线程数');
      expect(requestBody()).toEqual({ account_ids: [7] });
    },
  );
  it('names the rust driver and describes session reuse', async () => {
    fetchMock.mockResolvedValue(json(receipt({ started: [] }), 202));
    const h = setup({ readConfig: async () => [{ key: 'ACCOUNT_AT_REFRESH_DRIVER', value: 'rust' }] });
    await h.actions.invoke('account-refresh-token', context(['7']));
    const confirmation = h.deps.confirm.mock.calls[0]![0];
    expect(confirmation).toContain('Rust sentinel-rs');
    expect(confirmation).toContain('先复用该账号有效的登录会话');
    expect(confirmation).toContain('密码、2FA 或邮箱验证');
    expect(requestBody()).toEqual({ account_ids: [7] });
  });
  it('opens confirmation from already loaded refresh settings without waiting for GET', async () => {
    fetchMock.mockResolvedValue(json(receipt(), 202));
    const h = setup({ fallbackConfig: () => [{ key: 'ACCOUNT_AT_REFRESH_DRIVER', value: 'browser_roxy' }] });
    await h.actions.invoke('refreshSelectedToken', context());
    expect(h.q.readConfig).not.toHaveBeenCalled();
    expect(h.deps.confirm.mock.calls[0]![0]).toContain('Roxy 指纹浏览器');
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
  it('does not show failure wording when failed_count is zero', async () => {
    fetchMock.mockResolvedValue(json(receipt({ started_count: 5, busy_count: 0, failed_count: 0 }), 202));
    const h = setup();
    await h.actions.invoke('refreshSelectedToken', context());
    expect(messages(h)).toContain('刷新AT已入队 5 个，忙碌 0 个');
    expect(messages(h)).not.toContain('失败');
  });
  it('uses the saved-driver confirmation if config is unavailable', async () => {
    fetchMock.mockResolvedValue(json(receipt(), 202));
    const h = setup({
      readConfig: async () => {
        throw new Error('config unavailable');
      },
    });
    await h.actions.invoke('refreshSelectedToken', context());
    expect(h.deps.confirm.mock.calls[0]![0]).toContain('已保存的刷新驱动');
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
  it('default/empty config names the saved driver; cancelling restores controls without POST', async () => {
    const h = setup({}, { confirm: () => false });
    await h.actions.invoke('refreshSelectedToken', context(['7']));
    expect(h.deps.confirm.mock.calls[0]![0]).toContain('已保存的刷新驱动');
    expect(fetchMock).not.toHaveBeenCalled();
    expect(h.restore).toHaveBeenCalledTimes(1);
    expect(h.actions.isPending('refreshSelectedToken', context())).toBe(false);
  });
  it('单账号优先打开任务详情，缺少任务号时按目标和类型筛选且不打开旧日志', async () => {
    fetchMock
      .mockResolvedValueOnce(json(receipt({ started: [{ task_id: 71, email: 'seven@test' }] }), 202))
      .mockResolvedValueOnce(json(receipt(), 202));
    const h = setup();
    await h.actions.invoke('account-refresh-token', context(['7']));
    expect(h.q.openAccountTaskLog).toHaveBeenCalledWith(71, null);
    expect(h.q.openTasks).not.toHaveBeenCalled();
    expect(h.q.openLiveLog).not.toHaveBeenCalled();
    await h.actions.invoke('account-refresh-token', context(['7']));
    expect(h.q.openTasks).toHaveBeenCalledWith({ filters: { target: 'seven@test', type: 'token_refresh' } });
    expect(h.q.openLiveLog).not.toHaveBeenCalled();
  });
});
