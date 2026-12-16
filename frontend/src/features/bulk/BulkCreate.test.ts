import { DOMWrapper, flushPromises, mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { realAdapter } from '../../../tests/support/accounts/uiTestSupport';
import { BulkApiError } from '../../api/bulk';
import type { BulkApi, BulkCreateDependencies, BulkDraft, BulkRecord } from './contracts';
import { createBulkIntent } from './useBulkIntent';
import BulkCreate from './BulkCreate.vue';
const wrappers: ReturnType<typeof mount>[] = [];
function page(
  facets: Record<string, unknown[]> = { source: [{ value: 'cloudflare', count: 4 }] },
  seed?: BulkDraft,
  withFacetLabel = true,
) {
  const calls: { path: string; body?: BulkRecord }[] = [];
  let preparing = true;
  const api: BulkApi = {
    async request<T>(path: string, options?: RequestInit) {
      const body = options?.body ? JSON.parse(String(options.body)) : undefined;
      calls.push({ path, body });
      return (
        path === '/catalog'
          ? {
              operations: [
                {
                  key: 'plan_check',
                  version: 1,
                  label: '查询套餐',
                  parameter_schema: { timezone_offset_min: {} },
                },
                {
                  key: 'token_refresh',
                  version: 1,
                  label: '刷新 AT',
                  availability: { available: false, reason: '未配置驱动' },
                },
              ],
              limits: { concurrency_max: 128 },
              query_schema: { fields: [{ key: 'token', values: ['has', 'none'] }] },
              config_revision: 'r1',
            }
          : path.startsWith('/query-facets')
            ? { facets, matched: 4 }
            : path === '/selections'
              ? { id: '71', state: 'preparing' }
              : path.startsWith('/selections/')
                ? {
                    id: '71',
                    state: preparing ? 'preparing' : 'ready',
                    target_count: 4,
                    selection_revision: 1,
                  }
                : { id: '81' }
      ) as T;
    },
  };
  const callbacks = {
    navigate: vi.fn(),
    updateNavigation: vi.fn(),
    notify: vi.fn(),
    formatDateTime: String,
    openTask: vi.fn(),
    facetLabel: withFacetLabel ? (group: string, value: string) => `${group}:${value}` : undefined,
  };
  const deps: BulkCreateDependencies = {
    api,
    adapter: realAdapter(),
    storage: sessionStorage,
    callbacks,
    intents: createBulkIntent(api, sessionStorage, () => 'request-key'),
    now: Date.now,
  };
  const w = mount(BulkCreate, {
    attachTo: document.body,
    props: { navigation: { tab: 'bulk', view: 'create' }, deps, seed },
  });
  wrappers.push(w);
  return {
    w,
    calls,
    callbacks,
    ready() {
      preparing = false;
    },
  };
}
const doc = new DOMWrapper(document.body);
beforeEach(() =>
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  ),
);
async function openFilter(w: ReturnType<typeof mount>, field: string) {
  await w.get(`[data-filter-field="${field}"]`).trigger('click');
  await flushPromises();
  return doc.get(`[data-scope-panel="${field}"]`);
}
afterEach(() => {
  vi.unstubAllGlobals();
  wrappers.splice(0).forEach((w) => w.unmount());
  sessionStorage.clear();
  vi.useRealTimers();
});
describe('BulkCreate 实际表单', () => {
  it('旧草稿只包含失效筛选时不会显示为全部账号', async () => {
    sessionStorage.setItem(
      'turb_bulk_draft_v1',
      JSON.stringify({ query: { filters: { retired: ['yes'] } } }),
    );
    const { w } = page();
    await flushPromises();
    expect(w.get('[data-query-chips]').text()).not.toContain('全部未归档账号');
    expect(w.get('[data-bulk-create-summary]').text()).toBe('需重新选择账号范围');
  });

  it('没有密码字段 schema 时仍使用现代筛选选择需改密并保存查询', async () => {
    const { w } = page(
      {
        password: [
          { value: 'has', count: 3 },
          { value: 'change_required', count: 1 },
        ],
      },
      undefined,
      false,
    );
    await flushPromises();
    const panel = await openFilter(w, 'password');
    const choice = panel.get<HTMLInputElement>('input[value="change_required"]');
    expect(choice.element.closest('label')?.textContent).toContain('需要修改密码');
    await choice.setValue(true);
    expect(w.get('[data-query-chips]').text()).toContain('需要修改密码');
    expect(JSON.parse(sessionStorage.getItem('turb_bulk_draft_v1')!).query.filters.password).toEqual([
      'change_required',
    ]);
  });
  it('优惠选项显示可读标签、去重数量并保留已选零命中', async () => {
    const offer = 'offer_v1_0000000000000000000000000000000a';
    const seed: BulkDraft = {
      name: '',
      operation_key: 'plan_check',
      query: realAdapter().normalize({ filters: { promotion: [offer] } }),
      source: null,
      parameters: {},
      max_concurrency: 3,
    };
    const { w } = page(
      {
        promotion: [
          { value: offer, group: 'plus', label: 'Plus 其他折扣 12 个月', count: 0 },
          {
            value: 'offer_v1_0000000000000000000000000000000b',
            group: 'team',
            label: 'Team 免费 1 个月',
            count: 7,
          },
        ],
      },
      seed,
      false,
    );
    await flushPromises();
    const panel = await openFilter(w, 'promotion');
    const options = panel.findAll('.list-filter-options label');
    expect(options.map((option) => option.text())).toEqual([
      'Team 免费 1 个月7',
      'Plus 其他折扣 12 个月0',
      '无优惠0',
    ]);
    expect(panel.get<HTMLInputElement>(`input[value="${offer}"]`).element.checked).toBe(true);
    await panel.get('input[value="all_none"]').setValue(true);
    expect(w.get('[data-query-chips]').text()).toContain('无优惠');
    expect(JSON.parse(sessionStorage.getItem('turb_bulk_draft_v1')!).query.filters.promotion).toEqual([
      'all_none',
      offer,
    ]);
  });
  it('非优惠 catalog 选项不显示伪造数量', async () => {
    const { w } = page();
    await flushPromises();
    const panel = await openFilter(w, 'token');
    expect(panel.findAll('small')).toHaveLength(0);
  });
  it('批量筛选分组标题使用 BulkCreate 自身样式作用域', async () => {
    const { w } = page({
      promotion: [
        {
          value: 'offer_v1_0000000000000000000000000000000b',
          group: 'team',
          label: 'Team 免费 1 个月',
          count: 7,
        },
      ],
    });
    await flushPromises();
    const panel = await openFilter(w, 'promotion');
    expect(
      Object.keys(panel.get('.bulk-filter-group-title').attributes()).some((key) =>
        key.startsWith('data-v-'),
      ),
    ).toBe(true);
    expect(panel.get('.bulk-filter-group-title').text()).toBe('Team');
  });
  it('保留原三步创建、两种提交方式和全量匹配提示', async () => {
    const { w, calls, ready, callbacks } = page();
    await flushPromises();
    expect(w.text()).toContain('选择操作');
    expect(w.text()).toContain('批次设置');
    expect(w.text()).toContain('账号范围');
    expect(w.text()).toContain('当前条件匹配 4 个账号，将全部执行');
    await w.get('input[name="name"]').setValue('实际表单');
    await w.get('input[name="max_concurrency"]').setValue('5');
    await w.get('[data-bulk-action="create-paused"]').trigger('click');
    await flushPromises();
    expect(w.get<HTMLButtonElement>('[data-bulk-submit]').element.disabled).toBe(true);
    expect(w.get<HTMLInputElement>('input[name="name"]').element.disabled).toBe(true);
    ready();
    await w.vm.refresh();
    await flushPromises();
    expect(calls.find((call) => call.path === '/batches')?.body).toMatchObject({
      name: '实际表单',
      execution: { max_concurrency: 5, start_paused: true },
    });
    expect(callbacks.navigate).toHaveBeenCalledWith('detail', { batch_id: '81' });
  });
  it('复用账号查询字段并在清空后用已重置条件重新打开', async () => {
    const { w } = page();
    await flushPromises();
    const token = await openFilter(w, 'token');
    expect(token.text()).toContain('account_token:has');
    await w.get('[data-query="email"]').setValue('saved@example.test');
    const more = await openFilter(w, 'more');
    await more.get('[data-query="q"]').setValue('协议 jp');
    await more.get('[data-query="archived"]').setValue('only');
    expect(JSON.parse(sessionStorage.getItem('turb_bulk_draft_v1')!).query).toMatchObject({
      q: '协议 jp',
      archived: 'only',
      filters: { email: 'saved@example.test' },
    });
    expect(w.get('[data-query-chips]').text()).toContain('saved@example.test');
    await doc.get('button[aria-label="关闭更多查询筛选"]').trigger('click');
    await w.get('[data-clear-query="email"]').trigger('click');
    expect(w.get<HTMLInputElement>('[data-query="email"]').element.value).toBe('');
    await w.get('[data-bulk-action="clear-filters"]').trigger('click');
    const reset = await openFilter(w, 'more');
    expect(reset.get<HTMLSelectElement>('[data-query="archived"]').element.value).toBe('0');
    expect(reset.get<HTMLInputElement>('[data-query="q"]').element.value).toBe('');
  });
  it('点选项文字、计数和勾选框只切换一次，焦点短暂为空不关闭面板', async () => {
    const { w, calls } = page({
      promotion: [
        { value: 'offer_v1_0000000000000000000000000000000b', group: 'team', label: '试用', count: 7 },
      ],
    });
    await flushPromises();
    const panel = await openFilter(w, 'promotion');
    const label = panel.get('label'),
      box = label.get<HTMLInputElement>('input');
    const changed = vi.fn();
    box.element.addEventListener('change', changed);
    await w.get('[data-filter-field="promotion"]').trigger('focusout', { relatedTarget: null });
    for (const [target, expected] of [
      ['span', true],
      ['small', false],
      ['input', true],
    ] as const) {
      (label.get(target).element as HTMLElement).click();
      await flushPromises();
      expect(changed).toHaveBeenCalledTimes(1);
      changed.mockClear();
      expect(box.element.checked).toBe(expected);
      expect(panel.element.isConnected).toBe(true);
    }
    await w.setProps({ visible: false });
    await flushPromises();
    expect(panel.element.isConnected).toBe(false);
    expect(calls.some((call) => !!call.body)).toBe(false);
  });
  it('seed 固定名单隐藏查询编辑，返回条件后还原默认查询', async () => {
    const { w } = page();
    await flushPromises();
    await w.setProps({
      seed: {
        name: '固定名单',
        operation_key: 'plan_check',
        query: realAdapter().normalize({ archived: 'only' }),
        source: { kind: 'ids', entity: 'account', ids: ['9007199254740993', '5'] },
        parameters: {},
        max_concurrency: 3,
      },
    });
    expect(w.text()).toContain('已选 2 个账号');
    expect(w.get('[data-bulk-filters]').isVisible()).toBe(false);
    await w.get('[data-bulk-action="use-query"]').trigger('click');
    expect(w.get('[data-bulk-filters]').isVisible()).toBe(true);
    const restored = await openFilter(w, 'more');
    expect(restored.get<HTMLSelectElement>('[data-query="archived"]').element.value).toBe('0');
  });
  it('无效并发定位输入且范围请求为零', async () => {
    const { w, calls } = page();
    await flushPromises();
    await w.get('input[name="max_concurrency"]').setValue('0');
    await w.get('[data-bulk-create-form]').trigger('submit');
    await flushPromises();
    expect(w.get('[data-bulk-action-error]').text()).toContain('整数');
    expect(w.get('input[name="max_concurrency"]').attributes('aria-invalid')).toBe('true');
    expect(document.activeElement).toBe(w.get('input[name="max_concurrency"]').element);
    expect(calls.some((call) => call.path === '/selections')).toBe(false);
  });
  it('名单已使用时通知原因，保留原批次的查看入口', async () => {
    const { w, callbacks } = page();
    await flushPromises();
    vi.spyOn(w.props('deps').intents, 'submit')
      .mockResolvedValueOnce({ id: '71', state: 'ready', target_count: 4, selection_revision: 1 })
      .mockRejectedValueOnce(
        new BulkApiError('该名单已创建批次', 409, 'selection_consumed', { existing_batch_id: '81' }),
      );
    await w.get('[data-bulk-create-form]').trigger('submit');
    await flushPromises();
    expect(callbacks.notify).toHaveBeenCalledExactlyOnceWith(
      '创建失败：该名单已创建批次（selection_consumed），批次 #81',
    );
    expect(w.find('[role="alert"]').exists()).toBe(false);
    const link = w.findAll('button').find((button) => button.text() === '查看批次 #81')!;
    await link.trigger('click');
    expect(callbacks.navigate).toHaveBeenCalledExactlyOnceWith('detail', { batch_id: '81' });
  });
  it('操作不可用提示可见、不可用卡片带标记且并发预设可一键切换', async () => {
    const { w } = page();
    await flushPromises();
    const unavailableCard = w.get('input[value="token_refresh"]').element.closest('.bulk-operation')!;
    expect(unavailableCard.classList.contains('is-unavailable')).toBe(true);
    expect(unavailableCard.textContent).toContain('不可用');
    await w.get('input[value="token_refresh"]').setValue();
    expect(w.get('[data-bulk-operation-warning]').text()).toContain('未配置驱动');
    const preset20 = w.findAll('.bulk-preset-btn').find((btn) => btn.text().includes('20'))!;
    await preset20.trigger('click');
    expect(w.get<HTMLInputElement>('input[name="max_concurrency"]').element.value).toBe('20');
  });
});
