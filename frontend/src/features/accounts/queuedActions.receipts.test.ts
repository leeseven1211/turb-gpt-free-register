import { describe, expect, it, vi } from 'vitest';
import { context, fetchMock, json, messages, receipt, setup } from './queuedActionsTestSupport';
import { deferred } from '../../../tests/support/accounts/uiTestSupport';

describe('账号操作回执', () => {
  const uuid = /^[0-9a-f]{32}$|^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
  const requestKey = (index: number) =>
    new Headers(fetchMock.mock.calls[index]![1]?.headers).get('X-Account-Request-Key');

  it.each([
    ['plan-check', ['7']],
    ['checkSelectedPlans', ['7', '11']],
    ['account-live-check', ['7']],
    ['checkSelectedLive', ['7', '11']],
    ['account-refresh-token', ['7']],
    ['refreshSelectedToken', ['7', '11']],
  ])('%s 每次提交都发送新的回执查询键', async (name, ids) => {
    fetchMock.mockImplementation(async () => json(receipt({ started_count: 0 }), 202));
    const h = setup();
    await h.actions.invoke(name, context(ids));
    await h.actions.invoke(name, context(ids));
    expect(requestKey(0) || '').toMatch(uuid);
    expect(requestKey(1) || '').toMatch(uuid);
    expect(requestKey(0)).not.toBe(requestKey(1));
  });

  it('传输失联保留查询键，重新进入账号页可查询，重新提交使用新键', async () => {
    fetchMock
      .mockRejectedValueOnce(new TypeError('请求超时'))
      .mockResolvedValueOnce(json({ ok: true, found: false, items: [] }))
      .mockResolvedValueOnce(json(receipt(), 202))
      .mockResolvedValueOnce(
        json({ ok: true, found: true, items: [{ task_id: '9007199254740993', run_id: 72 }] }),
      );
    const h = setup();
    await h.actions.invoke('checkSelectedLive', context());
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(messages(h)).toContain('受理结果未确认');
    expect(h.restore).toHaveBeenCalledTimes(1);

    const remounted = setup();
    const receipts = remounted.actions.receipts!;
    const previous = receipts.entries.value[0]!;
    expect(previous.key).toBe(requestKey(0));
    await receipts.lookup(previous.key);
    expect(fetchMock.mock.calls[1]![0]).toBe('/api/accounts/operation-receipt');
    expect(fetchMock.mock.calls[1]![1]?.method).toBe('GET');
    expect(requestKey(1)).toBe(previous.key);
    expect(receipts.entries.value[0]?.message).toContain('暂未查到');

    await remounted.actions.invoke('checkSelectedLive', context(['11', '7']));
    expect(fetchMock.mock.calls[2]![1]?.method).toBe('POST');
    expect(requestKey(2)).not.toBe(previous.key);
    await receipts.lookup(previous.key);
    expect(receipts.entries.value[0]?.items).toEqual([{ task_id: '9007199254740993', run_id: 72 }]);
    expect(receipts.entries.value[0]?.message).toContain('当前查到 1 条任务回执');
    await receipts.open({ task_id: '9007199254740993', run_id: 72 });
    expect(remounted.q.openAccountTaskLog).toHaveBeenCalledWith('9007199254740993', 72);
    receipts.dismiss(previous.key);
    expect(setup().actions.receipts!.entries.value).toEqual([]);
  });

  it.each([
    [409, { ok: false, error: '计划查询已在执行' }],
    [503, { ok: false, feature: 'plan_check', error: '套餐查询配置不完整' }],
  ])('HTTP %s 明确拒绝时报告服务端原因，清除待查询的回执', async (status, response) => {
    fetchMock.mockResolvedValueOnce(json(response, status));
    const h = setup();
    await h.actions.invoke('plan-check', context(['7']));
    expect(messages(h)).toContain(response.error);
    expect(h.actions.receipts!.entries.value).toEqual([]);
    expect(setup().actions.receipts!.entries.value).toEqual([]);
  });

  it.each([
    [503, { ok: false, accepted: false, error: '套餐查询任务持久化失败' }],
    [504, { ok: false, error: '网关等待超时' }],
  ])('HTTP %s 无法确认入队时保留查询键并显示服务端原因', async (status, response) => {
    fetchMock.mockResolvedValueOnce(json(response, status));
    const h = setup();
    await h.actions.invoke('plan-check', context(['7']));
    expect(messages(h)).toContain('受理结果未确认');
    expect(messages(h)).toContain(response.error);
    expect(h.actions.receipts!.entries.value[0]?.key).toBe(requestKey(0));
    expect(setup().actions.receipts!.entries.value[0]?.key).toBe(requestKey(0));
  });

  it('等待受理超时立即恢复按钮，允许继续发起请求', async () => {
    const delayed = deferred<Response>();
    fetchMock.mockReturnValueOnce(delayed.promise).mockResolvedValueOnce(json(receipt(), 202));
    const h = setup();
    const first = h.actions.invoke('refreshSelectedToken', context());
    await vi.advanceTimersByTimeAsync(10000);
    await first;
    expect(h.restore).toHaveBeenCalledTimes(1);
    expect(messages(h)).toContain('受理结果未确认');
    expect(h.actions.receipts!.entries.value[0]?.key).toBe(requestKey(0));
    await h.actions.invoke('refreshSelectedToken', context());
    expect(requestKey(1)).not.toBe(requestKey(0));
    delayed.resolve(json(receipt(), 202));
  });

  it('收到回执后无需等日志或列表刷新就可继续操作', async () => {
    const log = deferred<void>(),
      refresh = deferred<void>();
    fetchMock.mockResolvedValue(json(receipt({ started: [{ task_id: 71, run_id: 72 }] }), 202));
    const h = setup({ openTasks: () => log.promise, refresh: () => refresh.promise });
    const finished = vi.fn();
    const first = h.actions.invoke('refreshSelectedToken', context()).then(finished);
    await vi.advanceTimersByTimeAsync(0);
    expect(h.q.openTasks).toHaveBeenCalledOnce();
    expect(h.q.refresh).toHaveBeenCalledOnce();
    expect(h.q.refreshSummary).toHaveBeenCalledOnce();
    expect(finished).toHaveBeenCalledOnce();
    expect(h.actions.isPending('refreshSelectedToken', context())).toBe(false);
    log.resolve();
    refresh.resolve();
    await first;
  });
});
