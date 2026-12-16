import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import DailyRegistrationStats from './DailyRegistrationStats.vue';
import type { DailyRegistrationStatsState } from './contracts';
import type { AccountQuerySpec } from '../accounts/queryAdapter';

const wrappers: ReturnType<typeof mount>[] = [];
const baseQuery: AccountQuerySpec = {
  schema_version: 1,
  entity: 'account',
  team_scope: 'all',
  plus_scope: 'all',
  archived: '0',
  q: '',
  date_from: '2026-11-24',
  date_to: '2026-11-24',
  plan: [],
  filters: {
    id: '',
    email: '',
    source: [],
    registration_driver: [],
    token: [],
    password: [],
    promotion: ['none'],
    totp: [],
    codex: [],
    account_status: [],
    email_status: [],
  },
  order: [{ field: 'id', direction: 'desc' }],
  limit: null,
};
const offers = [
  { key: 'offer-plus-half', plan: 'plus', label: 'Plus 半价 2个月', count: 20, stale_count: 1 },
  { key: 'offer-team-trial', plan: 'team', label: 'Team 免费 1个月', count: 30, stale_count: 0 },
  { key: 'offer-go-discount', plan: 'go', label: 'Go 减 25% 1个月', count: 10, stale_count: 0 },
];
const state: DailyRegistrationStatsState = {
  data: {
    ok: true,
    timezone: 'Asia/Shanghai',
    date_from: '2026-11-24',
    date_to: '2026-11-26',
    cohort_basis_label: '按账号首次入库日期统计',
    rows: [
      {
        date: '2026-11-24',
        total: 150,
        counts: { success: 90, failed: 60 },
        accounts_total: 100,
        promoted_accounts_total: 40,
        promotion_presence: { eligible: 40, none: 50, unknown: 10 },
        offers,
        unpromoted_count: 55,
        query: baseQuery,
      },
      {
        date: '2026-11-25',
        accounts_total: 200,
        promoted_accounts_total: 80,
        promotion_presence: { eligible: 80, none: 100, unknown: 20 },
        offers: [
          { ...offers[0]!, count: 10, stale_count: 0 },
          { ...offers[1]!, count: 60 },
        ],
        unpromoted_count: 100,
        query: { ...baseQuery, date_from: '2026-11-25', date_to: '2026-11-25' },
      },
      {
        date: '2026-11-26',
        accounts_total: 0,
        promoted_accounts_total: 0,
        promotion_presence: { eligible: 0, none: 0, unknown: 0 },
        offers: [],
        unpromoted_count: 0,
        query: { ...baseQuery, date_from: '2026-11-26', date_to: '2026-11-26' },
      },
    ],
    summary: {
      accounts_total: 300,
      promoted_accounts_total: 120,
      promotion_presence: { eligible: 120, none: 150, unknown: 30 },
      offers,
      unpromoted_count: 155,
      query: { ...baseQuery, date_to: '2026-11-26' },
    },
  },
  loading: false,
  error: '',
  updatedAt: '2026-11-26T12:00:00+08:00',
  requestedRange: null,
  displayedRange: { from: '2026-11-24', to: '2026-11-26' },
  scopeCurrent: true,
  load: vi.fn(),
};
function render(value = state) {
  const wrapper = mount(DailyRegistrationStats, { props: { state: value } });
  wrappers.push(wrapper);
  return wrapper;
}
beforeEach(() => {
  vi.useFakeTimers();
});
afterEach(() => {
  wrappers.splice(0).forEach((wrapper) => wrapper.unmount());
  vi.useRealTimers();
});

describe('DailyRegistrationStats', () => {
  it('显示预设实际数据日数量，空库不会伪造日期范围', () => {
    const wrapper = render({ ...state, data: { ...state.data!, recent_data_days: 7, data_day_count: 2 } });
    expect(wrapper.get('[data-daily-range]').text()).toContain('实际 2 个有数据日');
    expect(wrapper.get('[data-daily-range-7]').classes()).toContain('active');
    const empty = render({
      ...state,
      data: { ok: true, recent_data_days: 3, data_day_count: 0, date_from: null, date_to: null, rows: [] },
    });
    expect(empty.get('[data-daily-range]').text()).toBe('暂无有账号数据的日期');
    expect(empty.text()).toContain('暂无账号统计');
  });

  it('renders one combined chart for daily accounts and eligible share', () => {
    const wrapper = render();
    expect(wrapper.text()).toContain('每日账号数与优惠占比');
    expect(wrapper.text()).toContain('优惠占比');
    expect(wrapper.text()).not.toContain('每日账号总数');
    expect(wrapper.text()).not.toContain('每日有无优惠占比');
    expect(wrapper.text()).not.toContain('每日优惠种类占比');
    expect(wrapper.findAll('[data-daily-bar]')).toHaveLength(2);
    expect(wrapper.find('[data-daily-bar="2026-11-26"]').exists()).toBe(false);
    expect(wrapper.text()).toContain('仅显示有账号的日期');
    expect(wrapper.findAll('[data-daily-share-point]')).toHaveLength(2);
    expect(wrapper.findAll('[data-daily-presence]')).toHaveLength(0);
    expect(wrapper.get('[data-daily-range]').text()).toContain('2026-11-24 至 2026-11-26');
    expect(wrapper.get('[data-daily-range-3]').classes()).toContain('active');
  });

  it('隐藏首日和中间空日期后，柱形与对应日期的折线点保持对齐', () => {
    const wrapper = render({
      ...state,
      data: {
        ...state.data!,
        rows: [
          { ...state.data!.rows![2]!, date: '2026-11-23' },
          state.data!.rows![0]!,
          { ...state.data!.rows![2]!, date: '2026-11-25' },
          { ...state.data!.rows![1]!, date: '2026-11-26' },
        ],
      },
    });
    const bars = wrapper.findAll('[data-daily-bar]');
    expect(bars.map((bar) => bar.attributes('data-daily-bar'))).toEqual(['2026-11-24', '2026-11-26']);
    const plot = wrapper.get('.daily-quantity-plot').element as HTMLElement;
    const columns = Number(plot.style.gridTemplateColumns.match(/^repeat\((\d+),/)?.[1]);
    expect(columns).toBe(2);
    expect(plot.style.minWidth).toBe('160px');
    for (const [index, date, left] of [
      [0, '2026-11-24', 25],
      [1, '2026-11-26', 75],
    ] as const) {
      const point = wrapper.get(`[data-daily-share-point="${date}"]`).element as HTMLElement;
      expect(Number.parseFloat(point.style.left)).toBe(left);
      expect(((index + 0.5) / columns) * 100).toBe(left);
    }
    expect(wrapper.get('.daily-share-line').attributes('points')).toBe('25,60 75,60');
  });

  it('hides the chart when the selected range has no account data', () => {
    const wrapper = render({ ...state, data: { ...state.data!, rows: [state.data!.rows![2]!] } });
    expect(wrapper.findAll('[data-daily-bar]')).toHaveLength(0);
    expect(wrapper.text()).toContain('所选日期暂无账号统计');
  });

  it('sizes account columns and stacks eligible, none and unknown segments', () => {
    const wrapper = render();
    expect(wrapper.get('[data-daily-axis]').text()).toContain('账号数');
    expect(wrapper.findAll('[data-daily-axis-tick]').map((tick) => tick.text())).toEqual([
      '200',
      '150',
      '100',
      '50',
      '0',
    ]);
    expect(wrapper.get('[data-daily-share-axis]').text()).toContain('优惠占比');
    expect(wrapper.get('[data-daily-share-axis]').text()).toContain('100%');
    const first = wrapper.get('[data-daily-bar="2026-11-24"]');
    expect(first.get('[data-daily-account-total]').text()).toBe('100');
    expect(first.get('[data-daily-share-label]').text()).toBe('40%');
    expect(first.get('[data-daily-quantity]').attributes('style')).toContain('height: 50%');
    expect(first.get('[data-daily-segment="eligible"]').attributes('style')).toContain('height: 40%');
    expect(first.get('[data-daily-segment="none"]').attributes('style')).toContain('height: 50%');
    expect(first.get('[data-daily-segment="unknown"]').attributes('style')).toContain('height: 10%');
    expect(first.attributes('aria-label')).toContain('账号总数 100');
    expect(first.attributes('aria-label')).toContain('有优惠 40 个，占比 40%');
  });

  it('draws eligible share points from the full day account denominator', () => {
    const wrapper = render();
    const first = wrapper.get('[data-daily-share-point="2026-11-24"]');
    expect(first.attributes('title')).toContain('有优惠 40%');
    expect(first.attributes('style')).toContain('top: 60%');
    expect(first.attributes('style')).toContain('25%');
    const second = wrapper.get('[data-daily-share-point="2026-11-25"]');
    expect(second.attributes('title')).toContain('有优惠 40%');
    expect(second.attributes('style')).toContain('top: 60%');
    expect(second.attributes('style')).toContain('75%');
    expect(wrapper.find('[data-daily-share-point="2026-11-26"]').exists()).toBe(false);
  });

  it('keeps small non-zero share points visible in their labels', async () => {
    const wrapper = render();
    for (const [accounts, count, share] of [
      [999, 1, '0.1%'],
      [999, 26, '2.6%'],
      [67, 4, '5.97%'],
      [100000, 1, '<0.01%'],
    ] as const) {
      await wrapper.setProps({
        state: {
          ...state,
          data: {
            ...state.data!,
            rows: [
              {
                date: '2026-11-24',
                accounts_total: accounts,
                promotion_presence: { eligible: count, none: accounts - count, unknown: 0 },
              },
            ],
          },
        },
      });
      expect(wrapper.get('[data-daily-share-point="2026-11-24"]').attributes('title')).toContain(
        `有优惠 ${share}`,
      );
    }
  });

  it('keeps a neutral bar and no share point when presence data is missing', () => {
    const wrapper = render({
      ...state,
      data: {
        ...state.data!,
        rows: [
          { ...state.data!.rows![0]!, promotion_presence: null, offers: null, unpromoted_count: null },
          state.data!.rows![1]!,
        ],
      },
    });
    const first = wrapper.get('[data-daily-bar="2026-11-24"]');
    expect(first.find('[data-daily-neutral]').exists()).toBe(true);
    expect(first.find('[data-daily-segment="eligible"]').exists()).toBe(false);
    expect(first.attributes('aria-label')).toContain('优惠数据待查');
    expect(wrapper.find('[data-daily-share-point="2026-11-24"]').exists()).toBe(false);
    expect(
      wrapper.get('[data-daily-bar="2026-11-25"]').find('[data-daily-segment="eligible"]').exists(),
    ).toBe(true);
  });

  it('does not draw a misleading share when presence counts disagree with the day total', () => {
    const wrapper = render({
      ...state,
      data: {
        ...state.data!,
        rows: [{ ...state.data!.rows![0]!, promotion_presence: { eligible: 40, none: 100, unknown: 10 } }],
      },
    });
    const first = wrapper.get('[data-daily-bar="2026-11-24"]');
    expect(first.find('[data-daily-neutral]').exists()).toBe(true);
    expect(first.attributes('aria-label')).toContain('优惠数据待查');
    expect(wrapper.find('[data-daily-share-point="2026-11-24"]').exists()).toBe(false);
  });

  it('shows the range summary with eligible share', () => {
    const wrapper = render();
    const summary = wrapper.get('[data-daily-summary]').text();
    expect(summary).toContain('账号 300');
    expect(summary).toContain('有优惠 120（40%）');
    expect(summary).toContain('无优惠 150');
    expect(summary).toContain('待确认 30');
  });

  it('does not render the old bulk entry or date row actions', async () => {
    const wrapper = render();
    expect(wrapper.find('[data-daily-bulk]').exists()).toBe(false);
    expect(wrapper.find('[data-daily-summary-bulk]').exists()).toBe(false);
    expect(wrapper.find('[data-daily-row]').exists()).toBe(false);
    expect(wrapper.text()).not.toContain('新建查套餐批量');
    expect(wrapper.text()).not.toContain('新建区间查套餐批量');
    await wrapper.get('[data-daily-bar="2026-11-25"]').trigger('click');
    expect(wrapper.find('[data-daily-row]').exists()).toBe(false);
    expect(wrapper.get('[data-daily-bar="2026-11-25"]').attributes('aria-pressed')).toBe('true');
  });

  it('supports keyboard day selection and retains the selected day until a new range removes it', async () => {
    const wrapper = render();
    const first = wrapper.get('[data-daily-bar="2026-11-24"]');
    expect(
      wrapper.findAll('[data-daily-bar]').every((bar) => bar.attributes('aria-controls') === undefined),
    ).toBe(true);
    expect(first.attributes('tabindex')).toBe('0');
    await first.trigger('keydown', { key: 'End' });
    const last = wrapper.get('[data-daily-bar="2026-11-25"]');
    expect(last.attributes('aria-pressed')).toBe('true');
    expect(last.attributes('tabindex')).toBe('0');
    await wrapper.setProps({ state: { ...state, data: { ...state.data!, rows: [...state.data!.rows!] } } });
    expect(last.attributes('aria-pressed')).toBe('true');
    await last.trigger('keydown', { key: 'Home' });
    expect(first.attributes('aria-pressed')).toBe('true');
    await first.trigger('keydown', { key: 'ArrowRight' });
    expect(wrapper.get('[data-daily-bar="2026-11-25"]').attributes('aria-pressed')).toBe('true');
    await wrapper.setProps({ state: { ...state, data: { ...state.data!, rows: [state.data!.rows![0]!] } } });
    expect(wrapper.get('[data-daily-bar="2026-11-24"]').attributes('aria-pressed')).toBe('true');
    expect(wrapper.get('[data-daily-bar="2026-11-24"]').attributes('tabindex')).toBe('0');
  });

  it('keeps old successful figures visible during a local error and retries only the daily read', async () => {
    const load = vi.fn();
    const wrapper = render({ ...state, error: '统计暂不可用', load });
    expect(wrapper.get('[data-daily-error]').text()).toContain('统计暂不可用');
    expect(wrapper.findAll('[data-daily-bar]')).toHaveLength(2);
    await wrapper.get('[data-daily-retry]').trigger('click');
    expect(load).toHaveBeenCalledOnce();
  });

  it('新范围读取中或失败时提示旧数据范围，不再提示创建查套餐批量', async () => {
    const pending = {
      ...state,
      loading: true,
      scopeCurrent: false,
      requestedRange: { from: '2026-11-01', to: '2026-11-30' },
    };
    const wrapper = render(pending);
    expect(wrapper.get('[data-daily-stale]').text()).toContain('正在读取新日期范围');
    expect(wrapper.get('[data-daily-stale]').text()).toContain('上一成功范围');
    expect(wrapper.get('[data-daily-stale]').text()).not.toContain('查套餐批量');
    expect(wrapper.findAll('[data-daily-bar]')).toHaveLength(2);
    await wrapper.setProps({ state: { ...pending, loading: false, error: '统计暂不可用' } });
    expect(wrapper.get('[data-daily-stale]').text()).toContain('读取失败');
    expect(wrapper.get('[data-daily-stale]').text()).not.toContain('查套餐批量');
    expect(wrapper.findAll('[data-daily-bar]')).toHaveLength(2);
    await wrapper.setProps({ state });
    expect(wrapper.find('[data-daily-stale]').exists()).toBe(false);
  });

  it('requests recent data days and preserves custom date filters', async () => {
    vi.setSystemTime(new Date('2026-12-14T20:00:00Z'));
    const load = vi.fn();
    const wrapper = render({ ...state, load });
    await wrapper.get('[data-daily-range-3]').trigger('click');
    expect(load).toHaveBeenLastCalledWith({ recentDataDays: 3 });
    await wrapper.get('[data-daily-range-7]').trigger('click');
    expect(load).toHaveBeenLastCalledWith({ recentDataDays: 7 });
    await wrapper.get('[data-daily-range-30]').trigger('click');
    expect(load).toHaveBeenLastCalledWith({ recentDataDays: 30 });
    expect(wrapper.get('[data-daily-range-30]').text()).toBe('最近 30 个有数据日');
    const requestedBeforeCustom = load.mock.calls.length;
    await wrapper.get('[data-daily-range-custom]').trigger('click');
    expect(load).toHaveBeenCalledTimes(requestedBeforeCustom);
    expect((wrapper.get('input[aria-label="开始日期"]').element as HTMLInputElement).value).toBe(
      '2026-11-24',
    );
    await wrapper.get('input[aria-label="开始日期"]').setValue('2026-11-28');
    expect(load).toHaveBeenCalledTimes(requestedBeforeCustom);
    await wrapper.get('input[aria-label="开始日期"]').setValue('');
    expect(load).toHaveBeenCalledTimes(requestedBeforeCustom);
    await wrapper.get('input[aria-label="开始日期"]').setValue('2026-11-01');
    await wrapper.get('input[aria-label="结束日期"]').setValue('2026-11-03');
    await flushPromises();
    expect(load).toHaveBeenLastCalledWith({ from: '2026-11-01', to: '2026-11-03' });
  });

  it('点击和键盘切换日期后展示已选日期明细，缺失优惠数据时提示待查', async () => {
    const wrapper = render();
    const detail = () => wrapper.get('[data-daily-selected-detail]');
    expect(detail().text()).toContain('2026-11-24');
    expect(detail().text()).toContain('账号 100');
    expect(detail().text()).toContain('有优惠');
    expect(detail().text()).toContain('40%');

    await wrapper.get('[data-daily-bar="2026-11-25"]').trigger('click');
    expect(detail().text()).toContain('2026-11-25');
    expect(detail().text()).toContain('账号 200');
    expect(detail().text()).toContain('80');

    await wrapper.setProps({
      state: {
        ...state,
        data: { ...state.data!, rows: [{ ...state.data!.rows![0]!, promotion_presence: null }] },
      },
    });
    expect(detail().text()).toContain('2026-11-24');
    expect(detail().text()).toContain('优惠数据待查');
  });

  it('自定义日期开始晚于结束时显示校验提示且不触发请求，修正后恢复', async () => {
    const load = vi.fn();
    const wrapper = render({ ...state, load });
    await wrapper.get('[data-daily-range-custom]').trigger('click');
    await wrapper.get('input[aria-label="开始日期"]').setValue('2026-11-28');
    expect(wrapper.get('[data-daily-range-invalid]').text()).toBe('开始日期不能晚于结束日期');
    expect(load).not.toHaveBeenCalled();

    await wrapper.get('input[aria-label="开始日期"]').setValue('2026-11-20');
    await flushPromises();
    expect(wrapper.find('[data-daily-range-invalid]').exists()).toBe(false);
    expect(load).toHaveBeenCalledWith({ from: '2026-11-20', to: '2026-11-26' });
  });
});
