import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { nextTick } from 'vue';
import DashboardPage from './DashboardPage.vue';
import { createDashboardApi } from '../../api/dashboard';
import { DASHBOARD_POLL_MS } from './useDashboard';
import { DASHBOARD_DISMISSED_ALERTS_KEY } from './useDashboardAlerts';

const wrappers: ReturnType<typeof mount>[] = [];
const sample = {
  accounts: { total: 12, active: 10, archived: 2, codex_ready: 4, plans: { free: 8, plus: 4 } },
  email: {
    supply: {
      status: 'known',
      total: 20,
      available: 12,
      used: 6,
      failed: 2,
      disabled: 0,
      sources: [
        {
          source: 'outlook',
          label: 'Outlook',
          kind: 'local_pool',
          total: 20,
          available: 12,
          used: 6,
          failed: 2,
        },
      ],
    },
    sources: [],
  },
  jobs: {
    total: 5,
    counts: { success: 3, failed: 1, pending: 1, running: 0, stopping: 0 },
    today: '今天',
    today_counts: { success: 2, partial_success: 0, failed: 1 },
  },
  proxy: {
    platform: '1024proxy',
    active_leases: 2,
    leases: [
      { endpoint: '192.0.2.1:8080', region: 'US' },
      { endpoint: '192.0.2.2:8080', region: 'JP' },
    ],
  },
  codex: { total: 4, pending: 1, exported: 3 },
};

function setup(data: any = sample, capabilities: any = { features: { register: { enabled: true } } }) {
  const calls: string[] = [];
  const api = createDashboardApi(async (path) => {
    calls.push(path);
    if (path === '/api/dashboard') return data;
    return capabilities;
  });
  const wrapper = mount(DashboardPage, {
    attachTo: document.body,
    props: { api, deps: { visible: true, notify: vi.fn(), onNavigate: vi.fn(), onConfig: vi.fn() } },
  });
  wrappers.push(wrapper);
  return { wrapper, calls };
}
beforeEach(() => {
  vi.useFakeTimers();
  window.localStorage.clear();
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
});
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
  document.body.replaceChildren();
  window.localStorage.clear();
  vi.useRealTimers();
});

describe('dashboard Vue owner', () => {
  it('renders daily statistics before the core overview and its auxiliary reads finish', async () => {
    let resolveDashboard!: (value: any) => void;
    const api = {
      dashboard: () =>
        new Promise<any>((resolve) => {
          resolveDashboard = resolve;
        }),
      capabilities: async () => ({}),
      registrationDaily: async () => ({
        ok: true,
        date_from: '2026-11-26',
        date_to: '2026-11-26',
        rows: [
          {
            date: '2026-11-26',
            total: 3,
            counts: { success: 2, failed: 1 },
            accounts_total: 2,
            plans: { free: 2 },
            promoted_accounts_total: 1,
            promotion_presence: { eligible: 1, none: 1, unknown: 0 },
            offers: [
              { key: 'offer-team-trial', plan: 'team', label: 'Team 免费 1个月', count: 1, stale_count: 0 },
            ],
            unpromoted_count: 0,
          },
        ],
      }),
    };
    const wrapper = mount(DashboardPage, {
      attachTo: document.body,
      props: { api, deps: { visible: true } },
    });
    wrappers.push(wrapper);
    await flushPromises();
    expect(wrapper.find('.ov-section-head').exists()).toBe(false);
    expect(wrapper.find('button.ui-refresh-button').exists()).toBe(false);
    expect(wrapper.get('[data-daily-bar="2026-11-26"]').attributes('aria-label')).toContain(
      '有优惠 1 个，占比 50%',
    );
    expect(wrapper.get('[data-daily-share-point="2026-11-26"]').attributes('title')).toContain('有优惠 50%');
    expect(wrapper.get('[data-daily-bar="2026-11-26"]').text()).toContain('2');
    expect(wrapper.find('[data-daily-offer-row]').exists()).toBe(false);
    expect(wrapper.find('[data-daily-bulk]').exists()).toBe(false);
    expect(wrapper.find('[data-daily-summary-bulk]').exists()).toBe(false);
    expect(wrapper.find('[data-overview-card="accounts"]').exists()).toBe(false);
    expect(wrapper.findAll('[aria-label="正在读取总览"] i')).toHaveLength(6);
    expect(wrapper.findAll('.ov-skeleton-grid i')).toHaveLength(6);
    resolveDashboard(sample);
    await flushPromises();
    expect(wrapper.find('[aria-label="正在读取总览"]').exists()).toBe(false);
    expect(wrapper.find('.ov-skeleton-grid').exists()).toBe(false);
    expect(wrapper.findAll('[data-daily-bar]')).toHaveLength(1);
    expect(wrapper.find('[data-daily-row]').exists()).toBe(false);
    expect(wrapper.get('[data-overview-card="accounts"]').text()).toContain('10');
  });

  it('展示六个服务区域及实时统计，并统一单卡布局与文案口径', async () => {
    const { wrapper, calls } = setup();
    await flushPromises();
    expect(calls).toContain('/api/dashboard');
    expect(wrapper.find('.ov-section-head').exists()).toBe(false);
    expect(wrapper.findAll('.ov-grid > .ov-card')).toHaveLength(6);
    expect(wrapper.get('[data-overview-card="email"]').text()).toContain('12');
    expect(wrapper.get('[data-overview-card="accounts"]').text()).toContain('10');

    const codexCard = wrapper.get('[data-overview-card="codex"]');
    expect(codexCard.text()).toContain('4');
    expect(codexCard.text()).toContain('凭证总数');
    expect(codexCard.text()).not.toContain('已导出凭证');
    expect(codexCard.get('.ov-foot').text()).toBe('导出率 75% · 待导出 1 个');

    expect(wrapper.get('[data-overview-card="plans"]').text()).toContain('Plus');
    expect(wrapper.get('[data-overview-card="proxy"]').text()).toContain('1024Proxy');

    const jobsCard = wrapper.get('[data-overview-card="jobs"]');
    expect(jobsCard.text()).toContain('活跃任务');
    expect(jobsCard.text()).toContain('运行中');
    expect(jobsCard.text()).toContain('待处理');
    expect(jobsCard.text()).toContain('停止中');
    expect(jobsCard.text()).toContain('今天');
    expect(jobsCard.text()).toContain('共 5 个任务');
    expect(jobsCard.text()).toContain('进行中 1');
    expect(jobsCard.text()).toContain('成功 3');
    expect(jobsCard.text()).toContain('失败 1');
    expect(wrapper.findAll('.ov-pulse-item')).toHaveLength(6);
  });

  it.each([0, 1])('shows an actual ready rate for %i of 100 accounts', async (ready) => {
    const { wrapper } = setup(
      {
        ...sample,
        accounts: {
          ...sample.accounts,
          total: 100,
          active: 100,
          archived: 0,
          codex_ready: ready,
          plans: { free: 99, plus: 1 },
        },
      },
      {},
    );
    await flushPromises();
    const meter = wrapper.get('[data-overview-card="accounts"] .ov-meter');
    expect(meter.get('strong').text()).toBe(`${ready}%`);
    expect(meter.get('.ov-bar > i').attributes('style')).toContain(`width: ${ready}%`);
    expect(wrapper.get('[data-overview-card="codex"] .ov-foot').text()).toBe('导出率 75% · 待导出 1 个');
    const plus = wrapper
      .get('[data-overview-card="plans"]')
      .findAll('.ov-bars li')
      .find((row) => row.text().includes('Plus'))!;
    expect(plus.text()).toContain('1 · 1%');
  });

  it('surfaces an exhausted email pool as a warning and renders empty spent bar accurately', async () => {
    const { wrapper } = setup(
      {
        ...sample,
        email: {
          supply: {
            ...sample.email.supply,
            available: 0,
            used: 20,
            sources: [
              {
                source: 'outlook',
                label: 'Outlook',
                kind: 'local_pool',
                total: 20,
                available: 0,
                used: 20,
              },
            ],
          },
          sources: [],
        },
      },
      {},
    );
    await flushPromises();
    const emailCard = wrapper.get('[data-overview-card="email"]');
    expect(emailCard.text()).toContain('库存耗尽');
    expect(emailCard.get('.ov-bar.is-spent > i').attributes('style')).toContain('width: 0%');
    expect(wrapper.get('.ov-alerts').text()).toContain('邮箱池已用完');
    expect(wrapper.find('[data-overview-alert-dismiss="email_pool_exhausted"]').exists()).toBe(true);
  });

  it('支持忽略告警并在本地持久化，库存恢复后自动清除忽略记录重新提醒', async () => {
    const exhausted = {
      ...sample,
      email: {
        supply: {
          ...sample.email.supply,
          available: 0,
          used: 20,
          sources: [
            {
              source: 'outlook',
              label: 'Outlook',
              kind: 'local_pool',
              total: 20,
              available: 0,
              used: 20,
            },
          ],
        },
        sources: [],
      },
    };
    let currentData = exhausted;
    const api = createDashboardApi(async (path) => (path === '/api/dashboard' ? currentData : {}));
    const first = mount(DashboardPage, {
      attachTo: document.body,
      props: { api, deps: { visible: true } },
    });
    wrappers.push(first);
    await flushPromises();

    await first.get('[data-overview-alert-dismiss="email_pool_exhausted"]').trigger('click');
    expect(first.find('.ov-alerts').exists()).toBe(false);
    expect(JSON.parse(window.localStorage.getItem(DASHBOARD_DISMISSED_ALERTS_KEY) || '[]')).toEqual([
      'email_pool_exhausted',
    ]);
    first.unmount();
    wrappers.splice(wrappers.indexOf(first), 1);

    const second = mount(DashboardPage, {
      attachTo: document.body,
      props: { api, deps: { visible: true } },
    });
    wrappers.push(second);
    await flushPromises();
    expect(second.find('.ov-alerts').exists()).toBe(false);

    currentData = sample;
    await (second.vm as any).load();
    await flushPromises();
    expect(window.localStorage.getItem(DASHBOARD_DISMISSED_ALERTS_KEY)).toBeNull();

    currentData = exhausted;
    await (second.vm as any).load();
    await flushPromises();
    expect(second.get('.ov-alerts').text()).toContain('邮箱池已用完');
  });

  it('keeps an errored local supply visible as a read failure instead of zero', async () => {
    const { wrapper } = setup(
      {
        ...sample,
        email: {
          supply: {
            status: 'error',
            reason: 'offline',
            sources: [{ source: 'outlook', kind: 'local_pool', status: 'error' }],
          },
          sources: [],
        },
      },
      {},
    );
    await flushPromises();
    expect(wrapper.get('[data-overview-card="email"]').text()).toContain('读取失败');
    expect(wrapper.get('[data-overview-card="email"]').text()).not.toContain('库存耗尽');
    expect(wrapper.get('[data-overview-alert="email_pool_error"]').text()).toContain('邮箱池统计读取失败');
  });

  it('顶部脉搏与卡片口径保持一致（未配置邮箱与未启用注册代理）', async () => {
    const { wrapper } = setup(
      {
        ...sample,
        email: {
          supply: { status: 'known', total: 0, available: 0, used: 0, failed: 0, disabled: 0, sources: [] },
          sources: [],
        },
        proxy: { platform: '711proxy', active_leases: 0, leases: [] },
      },
      { features: { register: { enabled: true } }, proxy: { registration: { enabled: false } } },
    );
    await flushPromises();
    const pulse = wrapper.findAll('.ov-pulse-item');
    expect(pulse[0]!.text()).toContain('未配置');
    expect(pulse[0]!.text()).not.toContain('库存耗尽');
    expect(pulse[4]!.text()).toContain('未启用');
    expect(wrapper.get('[data-overview-card="email"]').text()).toContain('未配置');
    expect(wrapper.get('[data-overview-card="proxy"]').text()).toContain('未启用');
  });

  it('does not read while hidden and discards a late response after hiding', async () => {
    let resolve!: (value: any) => void;
    const api = createDashboardApi(
      vi.fn((path: string) =>
        path === '/api/dashboard'
          ? new Promise((r) => {
              resolve = r;
            })
          : Promise.resolve({}),
      ),
    );
    const wrapper = mount(DashboardPage, {
      attachTo: document.body,
      props: { api, deps: { visible: false } },
    });
    wrappers.push(wrapper);
    await (wrapper.vm as any).setVisible(true);
    expect(api).toBeTruthy();
    await (wrapper.vm as any).setVisible(false);
    resolve(sample);
    await flushPromises();
    expect(wrapper.find('[data-overview-card="accounts"]').exists()).toBe(false);
  });

  it('coalesces visible refreshes and polls from one owner', async () => {
    let resolve!: (value: any) => void;
    const read = vi.fn(
      () =>
        new Promise<any>((done) => {
          resolve = done;
        }),
    );
    const capabilities = vi.fn(async () => ({}));
    const wrapper = mount(DashboardPage, {
      attachTo: document.body,
      props: { api: { dashboard: read, capabilities }, deps: { visible: false } },
    });
    wrappers.push(wrapper);
    await (wrapper.vm as any).load();
    expect(read).not.toHaveBeenCalled();
    (wrapper.vm as any).setVisible(true);
    const first = (wrapper.vm as any).load(),
      second = (wrapper.vm as any).load();
    expect(read).toHaveBeenCalledTimes(1);
    resolve(sample);
    await Promise.all([first, second]);
    await flushPromises();
    read.mockResolvedValue(sample);
    await vi.advanceTimersByTimeAsync(DASHBOARD_POLL_MS);
    await flushPromises();
    expect(read).toHaveBeenCalledTimes(2);
    (wrapper.vm as any).setVisible(false);
    await vi.advanceTimersByTimeAsync(DASHBOARD_POLL_MS * 2);
    expect(read).toHaveBeenCalledTimes(2);
  });

  it('首次加载显示骨架屏并在后台轮询期间静默更新已显示的数据', async () => {
    let resolve!: (value: any) => void;
    const read = vi.fn(
      () =>
        new Promise<any>((done) => {
          resolve = done;
        }),
    );
    const wrapper = mount(DashboardPage, {
      attachTo: document.body,
      props: {
        api: { dashboard: read, capabilities: async () => ({}) },
        deps: { visible: true },
      },
    });
    wrappers.push(wrapper);
    await nextTick();
    expect(wrapper.find('.ov-section-head').exists()).toBe(false);
    expect(wrapper.find('button.ui-refresh-button').exists()).toBe(false);
    expect(wrapper.find('[aria-label="正在读取总览"]').exists()).toBe(true);
    expect(wrapper.findAll('.ov-skeleton-grid i')).toHaveLength(6);
    resolve(sample);
    await flushPromises();
    expect(wrapper.find('[aria-label="正在读取总览"]').exists()).toBe(false);
    expect(wrapper.get('[data-overview-card="accounts"]').text()).toContain('10');

    let pollResolve!: (value: any) => void;
    read.mockImplementation(
      () =>
        new Promise<any>((done) => {
          pollResolve = done;
        }),
    );
    await vi.advanceTimersByTimeAsync(DASHBOARD_POLL_MS);
    expect(wrapper.find('[aria-label="正在读取总览"]').exists()).toBe(false);
    expect(wrapper.get('[data-overview-card="accounts"]').text()).toContain('10');
    pollResolve({ ...sample, accounts: { ...sample.accounts, active: 18 } });
    await flushPromises();
    expect(wrapper.get('[data-overview-card="accounts"]').text()).toContain('18');
  });

  it('已加载总览在恢复可见时静默刷新并保留旧数据', async () => {
    const read = vi.fn(async () => sample);
    const wrapper = mount(DashboardPage, {
      attachTo: document.body,
      props: {
        api: { dashboard: read, capabilities: async () => ({}) },
        deps: { visible: true },
      },
    });
    wrappers.push(wrapper);
    await flushPromises();
    await (wrapper.vm as any).setVisible(false);
    let resolve!: (value: any) => void;
    read.mockImplementation(
      () =>
        new Promise<any>((done) => {
          resolve = done;
        }),
    );
    await (wrapper.vm as any).setVisible(true);
    await nextTick();
    expect(wrapper.find('[aria-label="正在读取总览"]').exists()).toBe(false);
    expect(wrapper.get('[data-overview-card="accounts"]').text()).toContain('10');
    resolve({ ...sample, accounts: { ...sample.accounts, active: 14 } });
    await flushPromises();
    expect(wrapper.get('[data-overview-card="accounts"]').text()).toContain('14');
  });

  it('首次加载失败后支持后台重试并保留旧错误，手动重试成功后恢复视图', async () => {
    let pollResolve!: (value: any) => void;
    let retryResolve!: (value: any) => void;
    const read = vi
      .fn()
      .mockRejectedValueOnce(new Error('首次读取失败'))
      .mockImplementationOnce(
        () =>
          new Promise<any>((done) => {
            pollResolve = done;
          }),
      );
    const wrapper = mount(DashboardPage, {
      attachTo: document.body,
      props: {
        api: { dashboard: read, capabilities: async () => ({}) },
        deps: { visible: true },
      },
    });
    wrappers.push(wrapper);
    await flushPromises();
    expect(wrapper.get('.ov-error').text()).toContain('首次读取失败');

    await vi.advanceTimersByTimeAsync(DASHBOARD_POLL_MS);
    await nextTick();
    expect(wrapper.find('[aria-label="正在读取总览"]').exists()).toBe(true);
    expect(wrapper.get('.ov-error').text()).toContain('首次读取失败');
    pollResolve(sample);
    await flushPromises();
    expect(wrapper.find('.ov-error').exists()).toBe(false);
    expect(wrapper.get('[data-overview-card="accounts"]').text()).toContain('10');

    read.mockRejectedValueOnce(new Error('再次读取失败')).mockImplementationOnce(
      () =>
        new Promise<any>((done) => {
          retryResolve = done;
        }),
    );
    await vi.advanceTimersByTimeAsync(DASHBOARD_POLL_MS);
    await flushPromises();
    expect(wrapper.get('.ov-error').text()).toContain('再次读取失败');
    await wrapper.get('.ov-error button').trigger('click');
    await nextTick();
    expect(wrapper.find('.ov-error').exists()).toBe(false);
    retryResolve(sample);
    await flushPromises();
    expect(wrapper.find('.ov-error').exists()).toBe(false);
  });

  it('discards pending reads and callbacks after unmount', async () => {
    let resolve!: (value: any) => void;
    const onReady = vi.fn(),
      onCapabilities = vi.fn(),
      read = vi.fn(
        () =>
          new Promise<any>((done) => {
            resolve = done;
          }),
      );
    const wrapper = mount(DashboardPage, {
      attachTo: document.body,
      props: {
        api: { dashboard: read, capabilities: async () => ({ features: { register: { enabled: true } } }) },
        deps: { visible: true, onReady, onCapabilities },
      },
    });
    wrappers.push(wrapper);
    wrapper.unmount();
    wrappers.splice(wrappers.indexOf(wrapper), 1);
    resolve(sample);
    await flushPromises();
    expect(onReady).not.toHaveBeenCalled();
    expect(onCapabilities).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(DASHBOARD_POLL_MS * 2);
    expect(read).toHaveBeenCalledTimes(1);
  });

  it('绑定六个卡片和服务脉搏的导航身份', async () => {
    const onNavigate = vi.fn();
    const api = createDashboardApi(async (path) => (path === '/api/dashboard' ? sample : {}));
    const wrapper = mount(DashboardPage, {
      attachTo: document.body,
      props: { api, deps: { visible: true, onNavigate } },
    });
    wrappers.push(wrapper);
    await flushPromises();
    const actions = [
      ['email', 'outlook'],
      ['accounts', 'accounts'],
      ['codex', 'codex'],
      ['plans', 'accounts'],
      ['proxy', 'proxy-traffic'],
      ['jobs', 'tasks'],
    ];
    for (const [id, tab] of actions) {
      onNavigate.mockClear();
      await wrapper.get(`[data-overview-action="${id}"]`).trigger('click');
      expect(onNavigate).toHaveBeenCalledExactlyOnceWith(tab);
    }
    const pulse = wrapper.findAll('.ov-pulse-item');
    expect(pulse).toHaveLength(actions.length);
    for (const [index, [, tab]] of actions.entries()) {
      onNavigate.mockClear();
      await pulse[index]!.trigger('click');
      expect(onNavigate).toHaveBeenCalledExactlyOnceWith(tab);
    }
  });
});
