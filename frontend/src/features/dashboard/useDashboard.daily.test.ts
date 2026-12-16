import { defineComponent, h } from 'vue';
import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { DailyRegistrationResponse, DashboardApi } from '../../api/dashboard';
import { useDashboard } from './useDashboard';

let wrapper: ReturnType<typeof mount> | undefined;
beforeEach(() => Object.defineProperty(document, 'hidden', { configurable: true, value: false }));
afterEach(() => {
  wrapper?.unmount();
  vi.useRealTimers();
});

describe('useDashboard daily registration owner', () => {
  it('轮询保留数据日模式并允许后端更新实际日期集合', async () => {
    vi.useFakeTimers();
    const read = vi.fn().mockResolvedValue({
      ok: true,
      recent_data_days: 3,
      date_from: '2024-01-02',
      date_to: '2026-11-26',
      rows: [],
    });
    const api: DashboardApi = {
      dashboard: async () => ({}),
      capabilities: async () => ({}),
      registrationDaily: read,
    };
    let owner!: ReturnType<typeof useDashboard>;
    wrapper = mount(
      defineComponent({
        setup() {
          owner = useDashboard(api, { visible: true });
          return () => h('div');
        },
      }),
    );
    await flushPromises();
    expect(owner.dailyScopeCurrent.value).toBe(true);
    read.mockResolvedValue({
      ok: true,
      recent_data_days: 3,
      date_from: '2025-02-03',
      date_to: '2026-11-27',
      rows: [],
    });
    await vi.advanceTimersByTimeAsync(20000);
    await flushPromises();
    expect(read.mock.calls.map((call) => call[0])).toEqual([{ recentDataDays: 3 }, { recentDataDays: 3 }]);
    expect(owner.dailyDisplayedRange.value).toMatchObject({
      from: '2025-02-03',
      to: '2026-11-27',
      recentDataDays: 3,
    });
    expect(owner.dailyScopeCurrent.value).toBe(true);
    vi.useRealTimers();
  });

  it('相同实际日期的不同模式仍标记新范围，迟到响应不能覆盖当前选择', async () => {
    const pending: Array<{
      resolve: (value: DailyRegistrationResponse) => void;
      signal: AbortSignal | undefined;
    }> = [];
    const api: DashboardApi = {
      dashboard: async () => ({}),
      capabilities: async () => ({}),
      registrationDaily: vi.fn(
        (_query, signal) =>
          new Promise<DailyRegistrationResponse>((resolve) => pending.push({ resolve, signal })),
      ),
    };
    let owner!: ReturnType<typeof useDashboard>;
    wrapper = mount(
      defineComponent({
        setup() {
          owner = useDashboard(api, { visible: true });
          return () => h('div');
        },
      }),
    );
    pending[0]!.resolve({
      ok: true,
      recent_data_days: 3,
      date_from: '2026-11-20',
      date_to: '2026-11-26',
      rows: [],
    });
    await flushPromises();
    const first = owner.loadDaily({ recentDataDays: 7 });
    expect(owner.dailyScopeCurrent.value).toBe(false);
    const current = owner.loadDaily({ from: '2026-11-20', to: '2026-11-26' });
    expect(pending[1]!.signal!.aborted).toBe(true);
    pending[2]!.resolve({
      ok: true,
      recent_data_days: null,
      date_from: '2026-11-20',
      date_to: '2026-11-26',
      rows: [],
      marker: 'custom',
    });
    await current;
    expect(owner.dailyScopeCurrent.value).toBe(true);
    pending[1]!.resolve({
      ok: true,
      recent_data_days: 7,
      date_from: '2026-11-20',
      date_to: '2026-11-26',
      rows: [],
      marker: 'late',
    });
    await first;
    expect(owner.daily.value?.marker).toBe('custom');
    expect(owner.dailyRequestedRange.value).toEqual({ from: '2026-11-20', to: '2026-11-26' });
  });

  it('keeps the selected range for an unparameterized retry and coalesces the same slow read', async () => {
    const calls: unknown[] = [];
    let resolve!: (value: DailyRegistrationResponse) => void;
    const api: DashboardApi = {
      dashboard: async () => ({}),
      capabilities: async () => ({}),
      registrationDaily: vi.fn((query) => {
        calls.push(query);
        return new Promise<DailyRegistrationResponse>((done) => {
          resolve = done;
        });
      }),
    };
    let owner!: ReturnType<typeof useDashboard>;
    const Host = defineComponent({
      setup() {
        owner = useDashboard(api, { visible: true });
        return () => h('div');
      },
    });
    wrapper = mount(Host);
    expect(calls).toEqual([{ recentDataDays: 3 }]);
    resolve({ ok: true, date_from: '2026-11-20', date_to: '2026-11-26', rows: [] });
    await flushPromises();
    const first = owner.loadDaily({ from: '2026-10-01', to: '2026-10-02' });
    const retry = owner.loadDaily();
    expect(retry).toBe(first);
    expect(calls.at(-1)).toEqual({ from: '2026-10-01', to: '2026-10-02' });
    resolve({ ok: true, date_from: '2026-10-01', date_to: '2026-10-02', rows: [] });
    await first;
    const retained = owner.loadDaily();
    expect(calls.at(-1)).toEqual({ from: '2026-10-01', to: '2026-10-02' });
    resolve({ ok: true, date_from: '2026-10-01', date_to: '2026-10-02', rows: [] });
    await retained;
  });

  it('marks a changed range stale until success and keeps the old scope usable on same-range failure', async () => {
    let settle!: {
      resolve: (value: DailyRegistrationResponse) => void;
      reject: (reason: unknown) => void;
    };
    const api: DashboardApi = {
      dashboard: async () => ({}),
      capabilities: async () => ({}),
      registrationDaily: vi.fn(
        (_from, _to) =>
          new Promise<DailyRegistrationResponse>((resolve, reject) => {
            settle = { resolve, reject };
          }),
      ),
    };
    let owner!: ReturnType<typeof useDashboard>;
    const Host = defineComponent({
      setup() {
        owner = useDashboard(api, { visible: true });
        return () => h('div');
      },
    });
    wrapper = mount(Host);
    settle.resolve({ ok: true, date_from: '2026-11-20', date_to: '2026-11-26', rows: [] });
    await flushPromises();

    const changed = owner.loadDaily({ from: '2026-11-01', to: '2026-11-30' });
    expect(owner.dailyScopeCurrent.value).toBe(false);
    settle.resolve({ ok: true, date_from: '2026-11-01', date_to: '2026-11-30', rows: [] });
    await changed;
    expect(owner.dailyScopeCurrent.value).toBe(true);

    const same = owner.loadDaily();
    expect(owner.dailyScopeCurrent.value).toBe(true);
    settle.reject(new Error('统计暂不可用'));
    await same;
    expect(owner.dailyScopeCurrent.value).toBe(true);
    expect(owner.dailyError.value).toBe('统计暂不可用');
  });
});
