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

describe('plan checks', () => {
  it('single plan POST has no confirmation and polls after an accepted receipt', async () => {
    fetchMock.mockResolvedValue(
      json({ ok: true, started: true, accepted: true, task_id: 20, message: '套餐查询已加入后台队列' }, 202),
    );
    const h = setup();
    await h.actions.invoke('plan-check', context(['7']));
    expect(fetchMock.mock.calls[0]![0]).toBe('/api/accounts/check-plan');
    expect(requestBody()).toEqual({ account_id: 7 });
    expect(h.deps.confirm).not.toHaveBeenCalled();
    expect(h.q.pollStatuses).toHaveBeenCalledTimes(1);
    expect(h.q.refresh).not.toHaveBeenCalled();
    expect(h.q.openAccountTaskLog).toHaveBeenCalledWith(20, null);
    expect(messages(h)).toContain('套餐查询已加入后台队列');
  });
  it('single plan failure polls once; bulk failure preserves its no-poll branch', async () => {
    fetchMock.mockImplementation(async () => json({ ok: false, error: '查询已在执行' }, 409));
    const h = setup();
    await h.actions.invoke('plan-check', context(['7']));
    expect(h.q.pollStatuses).toHaveBeenCalledTimes(1);
    expect(messages(h)).toContain('查询已在执行');
    h.q.pollStatuses.mockClear();
    await h.actions.invoke('checkSelectedPlans', context());
    expect(h.q.pollStatuses).not.toHaveBeenCalled();
    expect(messages(h)).toContain('批量查询失败: 查询已在执行');
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
  it('bulk plan uses all IDs, separate counts and normalized first three reasons', async () => {
    fetchMock.mockResolvedValue(
      json(
        receipt({
          started_count: 0,
          busy_count: 2,
          failed_count: 1,
          skipped: [
            { reason: ' missing\n mailbox ' },
            { error: 'already running' },
            { reason: 'x'.repeat(81) },
          ],
          failed: [{ error: 'last reason' }],
        }),
        202,
      ),
    );
    const h = setup();
    await h.actions.invoke('checkSelectedPlans', context());
    expect(requestBody()).toEqual({ account_ids: [7, 11] });
    expect(fetchMock.mock.calls[0]![0]).toBe('/api/accounts/check-plan-bulk');
    expect(messages(h)).toContain(
      '已入队 0 个，查询中跳过 2 个，入队失败 1 个，跳过 3 个；missing mailbox；already running；' +
        'x'.repeat(80) +
        '…；另有 1 条原因',
    );
    expect(h.q.pollStatuses).toHaveBeenCalledTimes(1);
  });
  it('keeps a failed child receipt as a reason rather than rejecting the accepted parent', async () => {
    fetchMock.mockResolvedValue(
      json(
        receipt({
          started_count: 0,
          started: [],
          failed_count: 1,
          failed: [{ id: 7, ok: false, error: 'child not queued' }],
        }),
        202,
      ),
    );
    const h = setup();
    await h.actions.invoke('checkSelectedPlans', context());
    expect(messages(h)).toContain('入队失败 1 个；child not queued');
    expect(messages(h)).not.toContain('批量查询失败');
    expect(h.q.pollStatuses).toHaveBeenCalledTimes(1);
    expect(h.q.openTasks).not.toHaveBeenCalled();
  });
  it('an accepted plan survives poll failure without duplicate poll or POST', async () => {
    fetchMock.mockResolvedValue(json(receipt(), 202));
    const h = setup({
      pollStatuses: async () => {
        throw new Error('read offline');
      },
    });
    await h.actions.invoke('plan-check', context(['7']));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(h.q.pollStatuses).toHaveBeenCalledTimes(1);
    expect(messages(h)).toContain('请求已处理，但页面更新失败: read offline');
    expect(messages(h)).not.toContain('提交失败');
  });
});

describe('live checks', () => {
  it('single and bulk always use the bulk endpoint with configured driver; only bulk shows workers', async () => {
    fetchMock.mockImplementation(async () => json(receipt({ live_check_driver: 'effective_driver' }), 202));
    const h = setup({ configuredLiveCheckDriver: () => null });
    await h.actions.invoke('account-live-check', context(['7']));
    expect(requestBody()).toEqual({ account_ids: [7], driver: null });
    expect(fetchMock.mock.calls[0]![0]).toBe('/api/accounts/check-live-bulk');
    expect(h.deps.confirm.mock.calls[0]![0]).toBe(
      '确定查活这个账号吗？\n\n只在线验证现有 accessToken，不会发送邮箱验证码，也不会刷新 AT。',
    );
    await h.actions.invoke('checkSelectedLive', context());
    expect(requestBody(1)).toEqual({ account_ids: [7, 11], driver: null });
    expect(h.deps.confirm.mock.calls[1]![0]).toContain('并发线程数：50');
    expect(messages(h)).toContain('配置驱动：默认，实际驱动：effective_driver');
    expect(h.q.openTasks.mock.calls.map((call) => call[0])).toEqual([
      { filters: { type: 'live_check', target: 'seven@test' } },
      { filters: { type: 'live_check', target: '' } },
    ]);
    expect(h.q.openLiveLog).not.toHaveBeenCalled();
    expect(h.q.refresh).toHaveBeenCalledTimes(2);
    expect(h.q.refreshSummary).toHaveBeenCalledTimes(2);
    expect(h.q.readConfig).not.toHaveBeenCalled();
  });
  it('uses the click scope after confirmation changes selection and never filters it by current rows', async () => {
    const input = context();
    fetchMock.mockResolvedValue(json(receipt(), 202));
    const h = setup(
      {},
      {
        confirm: () => {
          input.accountIds = ['99'];
          return true;
        },
      },
    );
    await h.actions.invoke('checkSelectedLive', input);
    expect(requestBody()).toEqual({ account_ids: [7, 11], driver: 'protocol' });
    expect(h.q.refresh.mock.calls[0]![0].accountIds).toEqual(['7', '11']);
    expect(Object.isFrozen(h.q.refresh.mock.calls[0]![0])).toBe(true);
  });
  it('does not open a skipped email log or issue a refresh when the POST fails', async () => {
    fetchMock
      .mockResolvedValueOnce(
        json(
          receipt({ started: [], started_count: 0, skipped: [{ email: 'skip@test', reason: '已废' }] }),
          202,
        ),
      )
      .mockResolvedValueOnce(json({ ok: false, error: '拒绝查活' }, 403));
    const h = setup();
    await h.actions.invoke('checkSelectedLive', context());
    expect(h.q.openLiveLog).not.toHaveBeenCalled();
    h.q.refresh.mockClear();
    await h.actions.invoke('checkSelectedLive', context());
    expect(h.q.refresh).not.toHaveBeenCalled();
    expect(messages(h)).toContain('查活失败: 拒绝查活');
  });
  it('acceptance keeps its receipt even if log or refresh navigation fails, without replay', async () => {
    fetchMock.mockResolvedValue(json(receipt(), 202));
    const h = setup({
      openTasks: () => {
        throw new Error('task center closed');
      },
    });
    await h.actions.invoke('checkSelectedLive', context());
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(messages(h)).toContain('查活已入队');
    expect(messages(h)).toContain('请求已处理，但页面更新失败: task center closed');
    expect(messages(h)).not.toContain('查活失败');
  });
});
