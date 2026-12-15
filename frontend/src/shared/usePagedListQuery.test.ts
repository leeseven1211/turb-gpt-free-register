import { describe, expect, it, vi } from 'vitest';
import { effectScope, nextTick, reactive } from 'vue';
import { usePagedListQuery } from './usePagedListQuery';

describe('usePagedListQuery', () => {
  it('batches size changes to page 1 and clamps out-of-range page once', async () => {
    const query = reactive({ page: 3, pageSize: 20 });
    const read = vi.fn().mockResolvedValue(undefined);
    const invalidate = vi.fn();

    const scope = effectScope();
    const pager = scope.run(() => usePagedListQuery(query, read, invalidate))!;

    pager.setSize(50);
    expect(query.page).toBe(1);
    expect(query.pageSize).toBe(50);
    expect(invalidate).toHaveBeenCalledTimes(1);

    await nextTick();
    expect(read).toHaveBeenCalledTimes(1);

    query.page = 5;
    const clearRows = vi.fn();
    const readPageAt = vi.fn().mockResolvedValueOnce({ total: 40 }).mockResolvedValueOnce({ total: 40 });

    const outcome = await pager.readPage(readPageAt, () => true, { clearRows });
    expect(readPageAt).toHaveBeenNthCalledWith(1, 5);
    expect(readPageAt).toHaveBeenNthCalledWith(2, 1);
    expect(query.page).toBe(1);
    expect(outcome?.outOfRange).toBe(false);
    expect(clearRows).not.toHaveBeenCalled();

    scope.stop();
  });
});
