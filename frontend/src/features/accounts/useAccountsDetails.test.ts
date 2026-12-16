// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { ApiError } from '../../api/client';
import type { AccountPlanDetailsResponse } from '../../api/accounts';
import { accountRow as row, deferred } from '../../../tests/support/accounts/uiTestSupport';
import {
  detailsResult,
  listResult,
  settle,
  setup,
  statusResult,
  statusRow,
} from '../../../tests/support/accounts/accountsControllerTestSupport';

describe('Accounts owner 详情版本和消费者', () => {
  it('列表已有完整公开详情时不隐式 GET，也不编造 compact revision', async () => {
    const h = setup();
    h.handlers.list = async () =>
      listResult([
        row(1, {
          account_promotions: [{ plan: 'plus', title: 'from list' }],
          promotion_query_snapshot: {},
          plan_check_country_results: [],
        }),
      ]);
    h.owner.setVisible(true);
    await settle();
    const drawer = h.owner.openPlanDetailsConsumer('1');
    const result = await drawer.loadPlanDetails('1', drawer.openGeneration);
    expect(result.accountId).toBe('1');
    expect(result.revision).toBe('');
    expect(result.item.account_promotions?.[0]?.title).toBe('from list');
    expect(h.detailsCalls).toHaveLength(0);
    drawer.release();
  });

  it('tooltip 与 drawer 同 ID/revision 只发一次 GET，同版本状态后复用完整详情', async () => {
    const h = setup();
    const pending = deferred<AccountPlanDetailsResponse>();
    h.handlers.details = () => pending.promise;
    h.owner.setVisible(true);
    await settle();
    await h.owner.pollStatuses();
    const tooltip = h.owner.openPlanDetailsConsumer('1');
    const drawer = h.owner.openPlanDetailsConsumer('1');
    expect(tooltip.openGeneration).not.toBe(drawer.openGeneration);
    const tipResult = tooltip.loadPlanDetails('1', tooltip.openGeneration);
    const drawerResult = drawer.loadPlanDetails('1', drawer.openGeneration);
    await settle();
    expect(h.detailsCalls).toHaveLength(1);
    expect(h.detailsCalls[0]!.id).toBe('1');
    pending.resolve(detailsResult('complete country/promotion evidence'));
    const [tip, detail] = await Promise.all([tipResult, drawerResult]);
    expect(tip.revision).toBe('v1');
    expect(detail).toEqual(tip);
    expect(detail.item.account_promotions?.[0]?.title).toBe('complete country/promotion evidence');
    h.handlers.statuses = async () => statusResult(undefined, { revision: 'status-2' });
    await h.owner.pollStatuses();
    const cached = await drawer.loadPlanDetails('1', drawer.openGeneration);
    expect(cached.item.account_promotions?.[0]?.title).toBe('complete country/promotion evidence');
    expect(h.detailsCalls).toHaveLength(1);
    tooltip.release();
    drawer.release();
  });

  it('v1 读取未完成时 status 升为 v2，两个消费者只收到共享的 v2', async () => {
    const h = setup();
    const first = deferred<AccountPlanDetailsResponse>();
    const second = deferred<AccountPlanDetailsResponse>();
    h.handlers.details = () => (h.detailsCalls.length === 1 ? first.promise : second.promise);
    h.owner.setVisible(true);
    await settle();
    await h.owner.pollStatuses();
    const tooltip = h.owner.openPlanDetailsConsumer('1');
    const drawer = h.owner.openPlanDetailsConsumer('1');
    const delivered: string[] = [];
    const tipResult = tooltip.loadPlanDetails('1', tooltip.openGeneration).then((value) => {
      delivered.push(value.revision);
      return value;
    });
    const drawerResult = drawer.loadPlanDetails('1', drawer.openGeneration).then((value) => {
      delivered.push(value.revision);
      return value;
    });
    await settle();
    expect(h.detailsCalls).toHaveLength(1);
    h.handlers.statuses = async () =>
      statusResult([statusRow(1, { plan_details_revision: 'v2' }), statusRow(2)], { revision: 'status-2' });
    await h.owner.pollStatuses();
    expect(h.detailsCalls[0]!.signal?.aborted).toBe(true);
    first.resolve(detailsResult('obsolete v1'));
    await settle();
    expect(delivered).toEqual([]);
    expect(h.detailsCalls).toHaveLength(2);
    second.resolve(detailsResult('current v2'));
    const results = await Promise.all([tipResult, drawerResult]);
    expect(delivered).toEqual(['v2', 'v2']);
    expect(results.map((value) => value.item.account_promotions?.[0]?.title)).toEqual([
      'current v2',
      'current v2',
    ]);
    expect(h.owner.items.value[0]?.account_promotions?.[0]?.title).not.toBe('obsolete v1');
    expect(h.detailsCalls).toHaveLength(2);
    tooltip.release();
    drawer.release();
  });

  it('释放 tooltip 只拒绝自己的待交付结果，不使同版本 drawer 失去共享请求', async () => {
    const h = setup();
    const pending = deferred<AccountPlanDetailsResponse>();
    h.handlers.details = () => pending.promise;
    h.owner.setVisible(true);
    await settle();
    await h.owner.pollStatuses();
    const tooltip = h.owner.openPlanDetailsConsumer('1');
    const drawer = h.owner.openPlanDetailsConsumer('1');
    const tipResult = tooltip.loadPlanDetails('1', tooltip.openGeneration).then(
      (value) => ({ value }),
      (error) => ({ error }),
    );
    const drawerResult = drawer.loadPlanDetails('1', drawer.openGeneration);
    await settle();
    tooltip.release();
    pending.resolve(detailsResult('drawer still open'));
    const tip = await tipResult;
    expect('error' in tip && tip.error.name).toBe('AbortError');
    const result = await drawerResult;
    expect(result.item.account_promotions?.[0]?.title).toBe('drawer still open');
    expect(h.detailsCalls).toHaveLength(1);
    drawer.release();
  });

  it('关闭旧 drawer 并打开另一账号后，旧 generation 迟到拒绝且新账号独立交付', async () => {
    const h = setup();
    const old = deferred<AccountPlanDetailsResponse>();
    const next = deferred<AccountPlanDetailsResponse>();
    h.handlers.details = (call) => (call.id === '1' ? old.promise : next.promise);
    h.owner.setVisible(true);
    await settle();
    await h.owner.pollStatuses();
    const first = h.owner.openPlanDetailsConsumer('1');
    const oldResult = first.loadPlanDetails('1', first.openGeneration).then(
      (value) => ({ value }),
      (error) => ({ error }),
    );
    await settle();
    first.release();
    const second = h.owner.openPlanDetailsConsumer('2');
    expect(second.openGeneration).not.toBe(first.openGeneration);
    const newResult = second.loadPlanDetails('2', second.openGeneration);
    await settle();
    old.resolve(detailsResult('wrong closed account'));
    next.resolve(detailsResult('right account'));
    const previous = await oldResult;
    expect('error' in previous && previous.error.name).toBe('AbortError');
    const current = await newResult;
    expect(current.accountId).toBe('2');
    expect(current.item.account_promotions?.[0]?.title).toBe('right account');
    await expect(h.owner.loadPlanDetails('2', first.openGeneration)).rejects.toMatchObject({
      name: 'AbortError',
    });
    second.release();
  });

  it('同版本 HTTP 失败交付给消费者，不自动循环重试详情 GET', async () => {
    const h = setup();
    h.handlers.details = async () => {
      throw new ApiError('明细暂不可用', 503);
    };
    h.owner.setVisible(true);
    await settle();
    await h.owner.pollStatuses();
    const drawer = h.owner.openPlanDetailsConsumer('1');
    await expect(drawer.loadPlanDetails('1', drawer.openGeneration)).rejects.toMatchObject({
      message: '明细暂不可用',
      status: 503,
    });
    await vi.advanceTimersByTimeAsync(15000);
    expect(h.detailsCalls).toHaveLength(1);
    expect(h.owner.items.value.map((item) => item.id)).toEqual([1, 2]);
    drawer.release();
  });

  it.each(['resolve', 'reject'] as const)(
    '最后一个消费者关闭后 v1 %s，版本已升 v2 也不隐式 GET',
    async (completion) => {
      const h = setup();
      const pending = deferred<AccountPlanDetailsResponse>();
      h.handlers.details = () => pending.promise;
      h.owner.setVisible(true);
      await settle();
      await h.owner.pollStatuses();
      const drawer = h.owner.openPlanDetailsConsumer('1');
      const result = drawer.loadPlanDetails('1', drawer.openGeneration).then(
        (value) => ({ value }),
        (error) => ({ error }),
      );
      await settle();
      drawer.release();
      h.handlers.statuses = async () =>
        statusResult([statusRow(1, { plan_details_revision: 'v2' }), statusRow(2)], { revision: 'status-2' });
      await h.owner.pollStatuses();
      if (completion === 'resolve') pending.resolve(detailsResult('closed old details'));
      else pending.reject(new DOMException('old request aborted', 'AbortError'));
      const outcome = await result;
      expect('error' in outcome && outcome.error.name).toBe('AbortError');
      await settle();
      expect(h.detailsCalls).toHaveLength(1);
      await vi.advanceTimersByTimeAsync(10000);
      expect(h.detailsCalls).toHaveLength(1);
    },
  );

  it('跨页仍打开的消费者可复用详情；显式关闭后释放缓存，重访同 revision 需要新详情', async () => {
    const h = setup();
    h.handlers.list = async (call) =>
      listResult(call.page === 1 ? [row(1)] : [row(11)], { page: call.page, total: 21 });
    h.handlers.statuses = async (call) =>
      statusResult([statusRow(call.page === 1 ? 1 : 11)], {
        page: call.page,
        total: 21,
        revision: `page-${call.page}`,
      });
    h.owner.setVisible(true);
    await settle();
    await h.owner.pollStatuses();
    const old = h.owner.openPlanDetailsConsumer('1');
    await old.loadPlanDetails('1', old.openGeneration);
    expect(h.detailsCalls).toHaveLength(1);
    h.owner.setPage(2);
    await settle();
    const stillOpen = await old.loadPlanDetails('1', old.openGeneration);
    expect(stillOpen.accountId).toBe('1');
    expect(h.detailsCalls).toHaveLength(1);
    old.release();
    await expect(old.loadPlanDetails('1', old.openGeneration)).rejects.toMatchObject({ name: 'AbortError' });
    h.owner.setPage(1);
    await settle();
    await h.owner.pollStatuses();
    const current = h.owner.openPlanDetailsConsumer('1');
    await current.loadPlanDetails('1', current.openGeneration);
    expect(h.detailsCalls).toHaveLength(2);
    current.release();
  });

  it('卸载中止详情读取并拒绝已销毁消费者，忽略 abort 的迟到结果不能写回', async () => {
    const h = setup();
    const pending = deferred<AccountPlanDetailsResponse>();
    h.handlers.details = () => pending.promise;
    h.owner.setVisible(true);
    await settle();
    await h.owner.pollStatuses();
    const drawer = h.owner.openPlanDetailsConsumer('1');
    const result = drawer.loadPlanDetails('1', drawer.openGeneration).then(
      (value) => ({ value }),
      (error) => ({ error }),
    );
    await settle();
    h.scope.stop();
    expect(h.detailsCalls[0]!.signal?.aborted).toBe(true);
    pending.resolve(detailsResult('after unmount'));
    const outcome = await result;
    expect('error' in outcome && outcome.error.name).toBe('AbortError');
    expect(h.owner.items.value[0]?.account_promotions?.[0]?.title).not.toBe('after unmount');
    expect(vi.getTimerCount()).toBe(0);
  });
});
