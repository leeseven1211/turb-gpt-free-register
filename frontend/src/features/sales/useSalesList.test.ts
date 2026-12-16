import { flushPromises } from '@vue/test-utils';
import { effectScope, watch } from 'vue';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { SalesListResponse } from '../../api/sales';
import { createFixtureApi, deferred, item, response } from '../../../tests/support/sales/salesTestSupport';
import { useSalesList } from './useSalesList';

const scopes: ReturnType<typeof effectScope>[] = [];

function setup() {
  const scope = effectScope();
  scopes.push(scope);
  const { api } = createFixtureApi();
  const read = vi.spyOn(api, 'list');
  const list = scope.run(() => useSalesList(api))!;
  return { list, read, scope };
}

afterEach(() => {
  scopes.splice(0).forEach((scope) => scope.stop());
  vi.restoreAllMocks();
});

describe('销售列表读取', () => {
  it('宿主重复通知显示时只读取一次，显式刷新仍可重新读取', async () => {
    const { list, read } = setup();
    list.setVisible(true);
    list.setVisible(true);
    await flushPromises();
    expect(read).toHaveBeenCalledTimes(1);
    await list.refresh();
    expect(read).toHaveBeenCalledTimes(2);
  });

  it('补读中总数再次收缩时停止自动读取并提示刷新，避免展示错页', async () => {
    const { list, read } = setup();
    read.mockResolvedValueOnce(response([item(1)], 1, 80));
    list.setVisible(true);
    await flushPromises();
    read.mockResolvedValueOnce(response([], 4, 60)).mockResolvedValueOnce(response([], 3, 40));
    list.setPage(4);
    await flushPromises();
    expect(read.mock.calls.map(([params]) => params.page)).toEqual([1, 4, 3]);
    expect(list.page.value).toBe(2);
    expect(list.total.value).toBe(40);
    expect(list.items.value).toEqual([]);
    expect(list.error.value).toContain('刷新');
    expect(list.loading.value).toBe(false);

    read.mockResolvedValueOnce(response([item(21)], 2, 40));
    await list.refresh();
    expect(list.items.value).toEqual([item(21)]);
    expect(list.error.value).toBe('');
  });

  it('销毁状态作用域时取消尚未发出的读取', async () => {
    const { list, read, scope } = setup();
    list.setVisible(true);
    await flushPromises();
    list.setStatus('listed');
    scope.stop();
    await flushPromises();
    expect(read).toHaveBeenCalledTimes(1);
    expect(list.loading.value).toBe(false);
  });

  it.each(['成功', '失败'] as const)('条件已提交时忽略旧读取%s，等候当前读取', async (oldOutcome) => {
    const { list, read, scope } = setup();
    const baseline = response([item(1)], 1, 90);
    read.mockResolvedValueOnce(baseline);
    list.setVisible(true);
    await flushPromises();

    const old = deferred<SalesListResponse>();
    const replacement = deferred<SalesListResponse>();
    read.mockImplementationOnce(() => old.promise).mockImplementationOnce(() => replacement.promise);
    void list.refresh();
    await Promise.resolve();
    expect(read).toHaveBeenCalledTimes(2);
    expect(list.loading.value).toBe(true);

    const changes = vi.fn();
    scope.run(() =>
      watch([list.items, list.total, list.counts, list.error, list.loading], changes, { flush: 'sync' }),
    );
    if (oldOutcome === '成功') old.resolve(response([item(99)], 1, 5));
    else old.reject(new Error('旧请求错误'));
    // 先让旧响应进入微任务队列，再同步提交查询，此时新读取尚未开始。
    list.setPage(2);
    expect.soft(read).toHaveBeenCalledTimes(2);
    await flushPromises();

    expect(read).toHaveBeenCalledTimes(3);
    expect(read).toHaveBeenLastCalledWith(expect.objectContaining({ page: 2 }));
    expect(changes).not.toHaveBeenCalled();
    expect(list.items.value).toEqual(baseline.items);
    expect(list.total.value).toBe(90);
    expect(list.counts.value).toEqual(baseline.counts);
    expect(list.error.value).toBe('');
    expect(list.loading.value).toBe(true);

    if (oldOutcome === '成功') {
      const current = response([item(21)], 2, 45);
      replacement.resolve(current);
      await flushPromises();
      expect(list.items.value).toEqual(current.items);
      expect(list.total.value).toBe(45);
      expect(list.counts.value).toEqual(current.counts);
      expect(list.error.value).toBe('');
    } else {
      replacement.reject(new Error('当前请求错误'));
      await flushPromises();
      expect(list.error.value).toBe('当前请求错误');
      expect(list.items.value).toEqual(baseline.items);
      expect(list.total.value).toBe(90);
      expect(list.counts.value).toEqual(baseline.counts);
    }
    expect(list.loading.value).toBe(false);
  });

  it('隐藏时取消待读取和在途结果，恢复时只读最终已提交条件', async () => {
    const { list, read } = setup();
    const old = deferred<SalesListResponse>();
    read.mockImplementationOnce(() => old.promise);
    list.setVisible(true);
    await flushPromises();
    expect(read).toHaveBeenCalledTimes(1);

    list.setStatus('listed');
    list.setVisible(false);
    list.setStatus('sold');
    list.setQuery('order-42');
    void list.search();
    list.setQuery('未提交草稿');
    old.resolve(response([item(99)], 1, 98));
    await flushPromises();
    expect.soft(read).toHaveBeenCalledTimes(1);
    expect(list.items.value).toEqual([]);
    expect(list.total.value).toBe(0);
    expect(list.counts.value).toEqual({ all: 0, for_sale: 0, listed: 0, sold: 0 });
    expect(list.error.value).toBe('');
    expect(list.loading.value).toBe(false);

    read.mockClear();
    list.setVisible(true);
    await flushPromises();
    expect(read).toHaveBeenCalledTimes(1);
    expect(read).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 1, status: 'sold', q: 'order-42' }),
    );
  });
});
