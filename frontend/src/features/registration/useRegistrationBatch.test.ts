import { describe, expect, it, vi } from 'vitest';
import type { JobsResponse, RegistrationApi } from '../../api/registration';
import { apiFixture, makeOwner } from '../../../tests/support/registration/registrationTestSupport';

function deferBatch(api: RegistrationApi) {
  let resolve!: (response: JobsResponse) => void, reject!: (error: Error) => void;
  vi.mocked(api.jobs).mockReturnValueOnce(
    new Promise<JobsResponse>((done, fail) => {
      resolve = done;
      reject = fail;
    }),
  );
  return { resolve, reject };
}

describe('注册页批次读取', () => {
  it('首次显示到批次读取完成前保持加载状态，同轮重复请求合并', async () => {
    const api = apiFixture(),
      pending = deferBatch(api);
    const owner = makeOwner({ api, visible: false });
    owner.setVisible(true);
    const first = owner.load({ coalesce: true });
    expect(owner.state.loading).toBe(true);
    expect(api.jobs).toHaveBeenCalledExactlyOnceWith(
      { batchId: '', refreshGeneration: 1 },
      expect.any(AbortSignal),
    );
    pending.resolve({ progress_batch: null, progress_batches: [] });
    await first;
    expect(owner.state.loading).toBe(false);
    expect(owner.state.batch).toBeNull();
  });

  it('自动刷新失败时持续显示错误，成功后清除错误并按批次终态停轮询', async () => {
    const api = apiFixture(),
      owner = makeOwner({ api, visible: true });
    await owner.load();
    owner.state.error = '上一次读取失败';
    const pending = deferBatch(api);
    const failed = owner.load({ automatic: true });
    expect(owner.state.error).toBe('上一次读取失败');
    pending.reject(new Error('本次读取仍失败'));
    await failed;
    expect(owner.state.error).toBe('本次读取仍失败');
    vi.mocked(api.jobs).mockResolvedValueOnce({
      progress_batch: { batch_id: 'b-1', items: [{ id: 1, status: 'success' }] },
    });
    await owner.load({ automatic: true });
    expect(owner.state.error).toBe('');
    await owner.load({ automatic: true });
    expect(api.jobs).toHaveBeenCalledTimes(3);
  });

  it('恢复同一批次时保持原卡片、全局状态计数和错误提示', async () => {
    const api = apiFixture(),
      owner = makeOwner({ api, visible: true });
    const batch = { batch_id: 'same', items: [{ id: '9007199254740993' }] };
    vi.mocked(api.jobs).mockResolvedValueOnce({ progress_batch: batch, status_counts: { active: 2 } });
    await owner.load();
    owner.state.error = '上一次读取失败';
    owner.setVisible(false);
    const pending = deferBatch(api);
    owner.setVisible(true);
    const restored = owner.load({ coalesce: true });
    expect(owner.state.loading).toBe(false);
    expect(owner.state.batch).toEqual(batch);
    expect(owner.state.error).toBe('上一次读取失败');
    pending.resolve({ progress_batch: batch });
    await restored;
    expect(owner.state.error).toBe('');
    expect(owner.state.statusCounts).toEqual({ active: 2 });
  });

  it('切换批次时显示加载状态，迟到响应不能覆盖当前卡片和计数', async () => {
    const api = apiFixture(),
      owner = makeOwner({ api, visible: true });
    await owner.load();
    const older = deferBatch(api),
      latest = deferBatch(api);
    const previous = owner.setBatch('old');
    expect(owner.state.loading).toBe(true);
    const current = owner.setBatch('next');
    expect(owner.state.loading).toBe(true);
    expect(owner.state.batch).toBeNull();
    latest.resolve({
      progress_batch: { batch_id: 'next', items: [{ id: 2 }] },
      status_counts: { active: 1 },
    });
    await current;
    older.resolve({ progress_batch: { batch_id: 'old', items: [{ id: 1 }] }, status_counts: { active: 9 } });
    await previous;
    expect(owner.state.loading).toBe(false);
    expect(owner.state.batch).toEqual({ batch_id: 'next', items: [{ id: 2 }] });
    expect(owner.state.statusCounts).toEqual({ active: 1 });
  });

  it('隐藏期间不读批次、忽略迟到响应，再次显示时读取最新结果', async () => {
    const api = apiFixture(),
      pending = deferBatch(api),
      owner = makeOwner({ api, visible: false });
    await owner.load();
    expect(api.jobs).not.toHaveBeenCalled();
    owner.setVisible(true);
    const first = owner.load({ coalesce: true });
    owner.setVisible(false);
    expect(vi.mocked(api.jobs).mock.calls[0]?.[1]?.aborted).toBe(true);
    pending.resolve({ progress_batch: { batch_id: 'late', items: [{ id: 1 }] } });
    await first;
    expect(owner.state.batch).toBeNull();
    owner.setVisible(true);
    await owner.load({ coalesce: true });
    expect(owner.state.batch?.items[0]?.id).toBe('9007199254740993');
  });
});
