// @vitest-environment jsdom
import { effectScope, nextTick, watch } from 'vue';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { tasksApi, type OperationList } from '../../api/tasks';
import { useTaskList } from './useTaskList';

vi.mock('../../api/tasks', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../../api/tasks')>()),
  tasksApi: { list: vi.fn() },
}));
const scopes: ReturnType<typeof effectScope>[] = [];
function setup() {
  const scope = effectScope();
  scopes.push(scope);
  return { list: scope.run(useTaskList)!, scope, read: vi.mocked(tasksApi.list) };
}
function response(id: number): OperationList {
  return {
    ok: true,
    items: [{ id, task_type: 'plan_check', status: 'success' }],
    total: 80,
    page: 1,
    page_size: 20,
    revision: String(id),
  };
}
function deferred<T>() {
  let resolve!: (value: T) => void, reject!: (reason: Error) => void;
  const promise = new Promise<T>((yes, no) => {
    resolve = yes;
    reject = no;
  });
  return { promise, resolve, reject };
}
beforeEach(() => {
  vi.useFakeTimers();
  vi.mocked(tasksApi.list).mockReset().mockResolvedValue(response(7));
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
});
afterEach(() => {
  scopes.splice(0).forEach((scope) => scope.stop());
  vi.useRealTimers();
});

describe('任务目标搜索调度', () => {
  it('连续输入从最后一次编辑等待250毫秒，只读取最终目标', async () => {
    const { list, read } = setup();
    list.setVisible(true);
    await vi.advanceTimersByTimeAsync(0);
    read.mockClear();
    list.onTargetInput('a');
    await vi.advanceTimersByTimeAsync(200);
    list.onTargetInput('  alpha  ');
    await vi.advanceTimersByTimeAsync(249);
    expect(list.filters.target).toBe('');
    expect(read).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(1);
    expect(read).toHaveBeenCalledTimes(1);
    expect(read).toHaveBeenLastCalledWith(
      expect.objectContaining({ target: 'alpha', page: 1 }),
      expect.any(AbortSignal),
    );
    await vi.advanceTimersByTimeAsync(510);
    expect(read).toHaveBeenCalledTimes(1);
  });

  it('Enter取代尚未发出的列筛选读取和草稿等待，不重复旧条件', async () => {
    const { list, read } = setup();
    list.setVisible(true);
    await vi.advanceTimersByTimeAsync(0);
    read.mockClear();
    list.filters.result = '超时';
    await nextTick();
    list.onTargetInput('pending');
    await vi.advanceTimersByTimeAsync(100);
    list.commitTarget(list.targetDraft.value);
    await vi.advanceTimersByTimeAsync(0);
    expect(read).toHaveBeenCalledTimes(1);
    expect(read).toHaveBeenLastCalledWith(
      expect.objectContaining({ target: 'pending', result: '超时' }),
      expect.any(AbortSignal),
    );
    await vi.advanceTimersByTimeAsync(600);
    expect(read).toHaveBeenCalledTimes(1);
  });

  it('后续页同轮提交目标和离散条件，只读取最终首页一次', async () => {
    const { list, read } = setup();
    list.setVisible(true);
    await vi.advanceTimersByTimeAsync(0);
    list.setPage(3);
    await vi.advanceTimersByTimeAsync(0);
    list.toggle(7, true);
    read.mockClear();
    list.commitTarget('alpha');
    list.filters.status = 'failed';
    await vi.advanceTimersByTimeAsync(0);
    expect(read).toHaveBeenCalledTimes(1);
    expect(read).toHaveBeenLastCalledWith(
      expect.objectContaining({ target: 'alpha', status: 'failed', page: 1 }),
      expect.any(AbortSignal),
    );
    expect(list.selected.value.size).toBe(0);
    await vi.advanceTimersByTimeAsync(600);
    expect(read).toHaveBeenCalledTimes(1);

    list.setPage(3);
    await nextTick();
    read.mockClear();
    // 翻页读取已经排入 nextTick，但尚未开始；新目标必须取代该待读取。
    list.commitTarget('replacement');
    await vi.advanceTimersByTimeAsync(0);
    expect(read).toHaveBeenCalledTimes(1);
    expect(read).toHaveBeenLastCalledWith(
      expect.objectContaining({ target: 'replacement', page: 1 }),
      expect.any(AbortSignal),
    );
    await vi.advanceTimersByTimeAsync(600);
    expect(read).toHaveBeenCalledTimes(1);
  });

  it('同轮外部目标取代顶部提交，后续列筛选仍等待260毫秒', async () => {
    const { list, read } = setup();
    list.setVisible(true);
    await vi.advanceTimersByTimeAsync(0);
    read.mockClear();
    list.commitTarget('typed');
    list.applyFilters({ target: 'external' });
    await vi.advanceTimersByTimeAsync(259);
    expect(read).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(1);
    expect(read).toHaveBeenCalledTimes(1);
    expect(read).toHaveBeenLastCalledWith(
      expect.objectContaining({ target: 'external' }),
      expect.any(AbortSignal),
    );
    read.mockClear();
    list.filters.target = 'column';
    await nextTick();
    await vi.advanceTimersByTimeAsync(259);
    expect(read).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(1);
    expect(read).toHaveBeenCalledTimes(1);
    expect(read).toHaveBeenLastCalledWith(
      expect.objectContaining({ target: 'column' }),
      expect.any(AbortSignal),
    );
  });

  it('隐藏期间草稿可提交但不读取，恢复只读取最终已提交目标', async () => {
    const { list, read } = setup();
    list.setVisible(true);
    await vi.advanceTimersByTimeAsync(0);
    read.mockClear();
    list.onTargetInput('hidden-target');
    await vi.advanceTimersByTimeAsync(100);
    list.setVisible(false);
    await vi.advanceTimersByTimeAsync(600);
    expect(list.filters.target).toBe('hidden-target');
    expect(read).not.toHaveBeenCalled();
    list.onTargetInput('not-committed');
    list.setVisible(true);
    await vi.advanceTimersByTimeAsync(0);
    expect(read).toHaveBeenCalledTimes(1);
    expect(read).toHaveBeenLastCalledWith(
      expect.objectContaining({ target: 'hidden-target' }),
      expect.any(AbortSignal),
    );
  });

  it.each(['成功', '失败'] as const)('顶部提交同步使旧读取%s失效，不瞬时写回列表状态', async (outcome) => {
    const { list, read, scope } = setup();
    const baseline = { ...response(7), facets: { status: [{ value: 'success', count: 80 }] } };
    read.mockResolvedValueOnce(baseline);
    list.setVisible(true);
    await vi.advanceTimersByTimeAsync(0);
    const old = deferred<OperationList>(),
      replacement = deferred<OperationList>();
    read.mockImplementationOnce(() => old.promise).mockImplementationOnce(() => replacement.promise);
    void list.refresh();
    expect(list.loading.value).toBe(true);
    const snapshots: { ids: unknown[]; total: number; facets: string; error: string; loading: boolean }[] =
      [];
    scope.run(() =>
      watch(
        [list.items, list.total, list.facets, list.error, list.loading],
        () =>
          snapshots.push({
            ids: list.items.value.map((item) => item.id),
            total: list.total.value,
            facets: JSON.stringify(list.facets.value),
            error: list.error.value,
            loading: list.loading.value,
          }),
        { flush: 'sync' },
      ),
    );
    if (outcome === '成功')
      old.resolve({ ...response(99), total: 1, facets: { status: [{ value: 'stale', count: 1 }] } });
    else old.reject(new Error('旧读取错误'));
    // 旧响应先进入微任务，随后同步提交；新读取开始前也不得短暂显示旧结果。
    list.commitTarget('current');
    await vi.advanceTimersByTimeAsync(0);
    expect
      .soft(
        snapshots.every(
          (value) =>
            value.ids.join() === '7' &&
            value.total === 80 &&
            !value.facets.includes('stale') &&
            value.error === '' &&
            value.loading,
        ),
      )
      .toBe(true);
    expect(read).toHaveBeenCalledTimes(3);
    expect(read).toHaveBeenLastCalledWith(
      expect.objectContaining({ target: 'current' }),
      expect.any(AbortSignal),
    );
    expect(list.loading.value).toBe(true);
    const current = { ...response(8), total: 40, facets: { status: [{ value: 'failed', count: 40 }] } };
    replacement.resolve(current);
    await vi.advanceTimersByTimeAsync(0);
    expect(list.items.value).toEqual(current.items);
    expect(list.total.value).toBe(40);
    expect(list.facets.value).toEqual(current.facets);
    expect(list.error.value).toBe('');
    expect(list.loading.value).toBe(false);
  });
});
