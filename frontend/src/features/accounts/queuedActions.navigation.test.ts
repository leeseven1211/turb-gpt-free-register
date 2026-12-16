import { describe, expect, it } from 'vitest';
import { context, fetchMock, json, messages, receipt, setup } from './queuedActionsTestSupport';

describe('任务中心导航契约', () => {
  const bulkCases = [
    ['checkSelectedPlans', 'plan_check'],
    ['checkSelectedLive', 'live_check'],
    ['refreshSelectedToken', 'token_refresh'],
  ] as const;
  it.each(bulkCases)('批量 %s 即使只选一个账号也按类型打开任务列表', async (name, type) => {
    const h = setup();
    fetchMock.mockResolvedValue(
      json(receipt({ started_count: 1, started: [{ task_id: 101, run_id: 102, email: 'seven@test' }] }), 202),
    );
    await h.actions.invoke(name, context(['7']));
    expect(h.q.openTasks).toHaveBeenCalledWith({ filters: { type, target: '' } });
    expect(h.q.openAccountTaskLog).not.toHaveBeenCalled();
    expect(h.q.openLiveLog).not.toHaveBeenCalled();
  });
  it.each(bulkCases)('批量 %s 全部未入队时不打开任务中心', async (name) => {
    const h = setup();
    const reason = '账号不可用';
    fetchMock.mockResolvedValue(
      json(
        receipt({
          started_count: 0,
          started: [],
          busy_count: 1,
          skipped_count: 1,
          skipped: [{ reason }],
        }),
        202,
      ),
    );
    await h.actions.invoke(name, context(['7']));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(h.q.openTasks).not.toHaveBeenCalled();
    expect(h.q.openAccountTaskLog).not.toHaveBeenCalled();
    expect(h.q.openLiveLog).not.toHaveBeenCalled();
    expect(messages(h)).toContain(reason);
  });
  const singleCases = [
    ['plan-check', 'plan_check', { ok: true, started: true, accepted: true }],
    ['account-live-check', 'live_check', receipt({ started: [{ email: 'seven@test' }] })],
    ['account-refresh-token', 'token_refresh', receipt({ started: [{ email: 'seven@test' }] })],
  ] as const;
  it.each(singleCases)('单账号 %s 无任务号时按目标和类型打开任务列表', async (name, type, response) => {
    const h = setup();
    fetchMock.mockResolvedValue(json(response, 202));
    const input = context(['7']);
    await h.actions.invoke(name, input);
    expect(h.q.openTasks).toHaveBeenCalledWith({ filters: { type, target: 'seven@test' } });
    expect(h.q.openAccountTaskLog).not.toHaveBeenCalled();
    expect(h.q.openLiveLog).not.toHaveBeenCalled();
  });
  it('单账号缺少邮箱时使用账号 ID 作为任务中心目标', async () => {
    const h = setup();
    fetchMock.mockResolvedValue(json({ ok: true, accepted: true }, 202));
    await h.actions.invoke('plan-check', {
      ...context(['7']),
      expectedEmails: {},
      rowHints: [],
    });
    expect(h.q.openTasks).toHaveBeenCalledWith({ filters: { type: 'plan_check', target: '7' } });
  });
});
