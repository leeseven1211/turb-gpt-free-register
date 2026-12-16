import { defineComponent, h } from 'vue';
import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { DashboardApi } from '../../api/dashboard';
import type { DashboardDeps } from './contracts';
import { DASHBOARD_POLL_MS, useDashboard } from './useDashboard';

function deferred() {
  let resolve!: (value: any) => void, reject!: (reason: unknown) => void;
  const promise = new Promise<any>((done, fail) => {
    resolve = done;
    reject = fail;
  });
  return { promise, resolve, reject };
}

const wrappers: ReturnType<typeof mount>[] = [];
function setup(api: DashboardApi, deps: DashboardDeps = {}) {
  let owner!: ReturnType<typeof useDashboard>;
  const Host = defineComponent({
    setup() {
      owner = useDashboard(api, { visible: true, ...deps });
      return () => h('div');
    },
  });
  const wrapper = mount(Host);
  wrappers.push(wrapper);
  return { owner, wrapper };
}

beforeEach(() => {
  vi.useFakeTimers();
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
});
afterEach(() => {
  wrappers.splice(0).forEach((wrapper) => wrapper.unmount());
  vi.useRealTimers();
});

describe('useDashboard independent response timing', () => {
  it('在能力检查结束前发布核心数据并结束加载', async () => {
    const dashboard = deferred(),
      capabilities = deferred();
    const onReady = vi.fn(),
      onCapabilities = vi.fn(),
      notify = vi.fn();
    const { owner } = setup(
      {
        dashboard: () => dashboard.promise,
        capabilities: () => capabilities.promise,
      },
      { onReady, onCapabilities, notify },
    );
    const wholeLoad = owner.load();
    let settled = false;
    void wholeLoad.then(() => {
      settled = true;
    });

    dashboard.resolve({ accounts: { active: 10 } });
    await flushPromises();
    expect(owner.data.value).toEqual({ accounts: { active: 10 } });
    expect(owner.loading.value).toBe(false);
    expect(owner.error.value).toBe('');
    expect(onReady).toHaveBeenCalledOnce();
    expect(owner.updatedAt.value).not.toBeNull();
    const updatedAt = owner.updatedAt.value;
    expect(settled).toBe(false);

    capabilities.resolve({ features: { register: { enabled: false } } });
    await flushPromises();
    expect(owner.caps.value).toEqual({ features: { register: { enabled: false } } });
    expect(onCapabilities).toHaveBeenCalledExactlyOnceWith({ features: { register: { enabled: false } } });
    await wholeLoad;
    expect(settled).toBe(true);
    expect(owner.updatedAt.value).toBe(updatedAt);
    expect(onReady).toHaveBeenCalledOnce();
    expect(notify).not.toHaveBeenCalled();
  });

  it('coalesces the whole refresh without restoring core loading while auxiliaries are pending', async () => {
    const dashboard = deferred(),
      capabilities = deferred();
    const read = vi.fn(() => dashboard.promise),
      dailyRead = vi.fn(async () => ({ ok: true, rows: [] }));
    const { owner } = setup({
      dashboard: read,
      capabilities: () => capabilities.promise,
      registrationDaily: dailyRead,
    });
    const first = owner.load();
    expect(owner.load()).toBe(first);
    expect(owner.loading.value).toBe(true);
    dashboard.resolve({ accounts: { active: 10 } });
    await flushPromises();

    expect(owner.load()).toBe(first);
    expect(owner.loading.value).toBe(false);
    await vi.advanceTimersByTimeAsync(DASHBOARD_POLL_MS * 2);
    expect(read).toHaveBeenCalledOnce();
    expect(dailyRead).toHaveBeenCalledOnce();
    expect(owner.loading.value).toBe(false);

    capabilities.resolve({});
    await first;
    await vi.advanceTimersByTimeAsync(DASHBOARD_POLL_MS);
    await flushPromises();
    expect(read).toHaveBeenCalledTimes(2);
    expect(dailyRead).toHaveBeenCalledTimes(2);
    expect(owner.loading.value).toBe(false);
  });

  it('reports core failure immediately while auxiliary completion keeps that error intact', async () => {
    const dashboard = deferred(),
      capabilities = deferred();
    const notify = vi.fn(),
      onReady = vi.fn();
    const { owner } = setup(
      {
        dashboard: () => dashboard.promise,
        capabilities: () => capabilities.promise,
      },
      { notify, onReady },
    );
    const pending = owner.load();
    dashboard.reject(new Error('总览读取超时'));
    await flushPromises();
    expect(owner.error.value).toBe('总览读取超时');
    expect(owner.loading.value).toBe(false);
    expect(notify).not.toHaveBeenCalled();
    expect(owner.load()).toBe(pending);
    expect(owner.loading.value).toBe(false);

    capabilities.resolve({ features: { register: { enabled: false } } });
    await pending;
    expect(owner.error.value).toBe('总览读取超时');
    expect(owner.caps.value.features?.register?.enabled).toBe(false);
    expect(owner.updatedAt.value).toBeNull();
    expect(onReady).not.toHaveBeenCalled();
    expect(notify).not.toHaveBeenCalled();
  });

  it('keeps successful core data when auxiliaries fail without a failure notification', async () => {
    const dashboard = deferred(),
      capabilities = deferred();
    const notify = vi.fn();
    const { owner } = setup(
      {
        dashboard: () => dashboard.promise,
        capabilities: () => capabilities.promise,
      },
      { notify },
    );
    const pending = owner.load();
    dashboard.resolve({ accounts: { active: 10 } });
    await flushPromises();
    expect(owner.data.value?.accounts?.active).toBe(10);
    capabilities.reject(new Error('能力读取失败'));
    await pending;
    expect(owner.error.value).toBe('');
    expect(owner.caps.value).toEqual({});
    expect(notify).not.toHaveBeenCalled();
  });

  it.each(['route-hidden', 'document-hidden', 'unmount'])(
    'discards late auxiliary responses after %s',
    async (mode) => {
      const capabilities = deferred();
      const onCapabilities = vi.fn();
      let signal!: AbortSignal;
      const { owner, wrapper } = setup(
        {
          dashboard: async () => ({ accounts: { active: 10 } }),
          capabilities: (nextSignal) => {
            signal = nextSignal!;
            return capabilities.promise;
          },
        },
        { onCapabilities },
      );
      const pending = owner.load();
      await flushPromises();
      expect(owner.data.value?.accounts?.active).toBe(10);
      if (mode === 'route-hidden') owner.setVisible(false);
      else if (mode === 'document-hidden') {
        Object.defineProperty(document, 'hidden', { configurable: true, value: true });
        document.dispatchEvent(new Event('visibilitychange'));
      } else {
        wrapper.unmount();
        wrappers.splice(wrappers.indexOf(wrapper), 1);
      }
      expect(signal.aborted).toBe(true);
      capabilities.resolve({ features: { register: { enabled: false } } });
      await pending;
      expect(owner.caps.value).toEqual({});
      expect(onCapabilities).not.toHaveBeenCalled();
      expect(owner.loading.value).toBe(false);
    },
  );

  it('prevents old auxiliaries and finalizers from overwriting a newer visible request', async () => {
    const oldCaps = deferred(),
      nextDash = deferred(),
      nextCaps = deferred();
    const onCapabilities = vi.fn();
    const { owner } = setup(
      {
        dashboard: vi
          .fn()
          .mockResolvedValueOnce({ accounts: { active: 10 } })
          .mockImplementation(() => nextDash.promise),
        capabilities: vi
          .fn()
          .mockImplementationOnce(() => oldCaps.promise)
          .mockImplementation(() => nextCaps.promise),
      },
      { onCapabilities },
    );
    const oldLoad = owner.load();
    await flushPromises();
    owner.setVisible(false);
    owner.setVisible(true);
    const newLoad = owner.load();
    expect(owner.loading.value).toBe(true);
    oldCaps.resolve({ features: { register: { enabled: false } } });
    await oldLoad;
    expect(owner.load()).toBe(newLoad);
    expect(owner.loading.value).toBe(true);
    expect(owner.caps.value).toEqual({});
    expect(onCapabilities).not.toHaveBeenCalled();

    nextDash.resolve({ accounts: { active: 20 } });
    nextCaps.resolve({ features: { register: { enabled: true } } });
    await newLoad;
    expect(owner.data.value?.accounts?.active).toBe(20);
    expect(owner.caps.value.features?.register?.enabled).toBe(true);
    expect(onCapabilities).toHaveBeenCalledOnce();
    expect(owner.loading.value).toBe(false);
  });
});
