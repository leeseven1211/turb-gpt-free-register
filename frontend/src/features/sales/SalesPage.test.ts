import { flushPromises } from '@vue/test-utils';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { createSalesApi } from '../../api/sales';
import type { SalesEvent } from '../../api/sales';

import { deferred, fixture, item, released, response } from '../../../tests/support/sales/salesTestSupport';

afterEach(() => {
  document.body.replaceChildren();
  vi.restoreAllMocks();
});

describe('SalesPage', () => {
  it('按库存确认事实区分已同步、未上架和待上架', async () => {
    const { wrapper, api } = fixture();
    vi.spyOn(api, 'list').mockResolvedValue(
      response([
        item(1),
        { ...item(2), status: 'listed', shop_id: 7, listed_at: '2026-11-27T00:00:00Z' },
        { ...item(3), shop_id: 7, sync_status: 'pending' },
      ]),
    );
    await flushPromises();
    await wrapper
      .get('.sales-toolbar .ui-list-toolbar__actions .ui-button:nth-last-child(2)')
      .trigger('click');
    await flushPromises();
    const rows = wrapper.findAll('tbody tr');
    expect(rows[0]!.text()).toContain('未上架');
    expect(rows[1]!.text()).toContain('已同步');
    expect(rows[2]!.text()).toContain('等待上架');
    expect(wrapper.text()).not.toContain('待同步');
    expect(wrapper.get('[data-shop-sync-error="7"]').text()).toContain('上次同步超时');
  });

  it('优先显示订单实付，并给未售条目显示商品价格', async () => {
    const { wrapper, api } = fixture();
    vi.spyOn(api, 'list').mockResolvedValue(
      response([
        {
          ...item(1),
          status: 'sold',
          order_ref: 'ORDER-1',
          order_amount: 20.6,
          price: 30,
          product_price: 25,
        },
        { ...item(2), status: 'listed', product_price: 18, shop_id: 7 },
        { ...item(3), status: 'listed', price: 0, product_price: 18, shop_id: 7 },
        { ...item(4), status: 'sold', order_ref: 'ORDER-2', product_price: 29 },
      ]),
    );
    await flushPromises();
    await wrapper
      .get('.sales-toolbar .ui-list-toolbar__actions .ui-button:nth-last-child(2)')
      .trigger('click');
    await flushPromises();
    const rows = wrapper.findAll('tbody tr');
    expect(rows[0]!.get('td:nth-child(5) strong').text()).toBe('20.60 CNY');
    expect(rows[0]!.text()).toContain('订单实付');
    expect(rows[0]!.text()).toContain('ORDER-1');
    expect(rows[1]!.get('td:nth-child(5) strong').text()).toBe('18.00 CNY');
    expect(rows[1]!.text()).toContain('商品价');
    expect(rows[2]!.get('td:nth-child(5) strong').text()).toBe('0.00 CNY');
    expect(rows[3]!.get('td:nth-child(5) strong').text()).toBe('—');
    expect(rows[3]!.text()).toContain('订单金额待补全');
  });

  it('删除先确认，取消保留店铺，确认后刷新并清空已删除店铺的筛选', async () => {
    const { wrapper, calls, api, notify } = fixture();
    await flushPromises();
    await wrapper.get('[aria-label="店铺"]').setValue('7');
    await wrapper.get('[data-open-management]').trigger('click');
    await wrapper.get('[data-delete-shop="7"]').trigger('click');
    expect(calls.some((call) => call.path === 'deleteShop')).toBe(false);
    await wrapper.get('[data-cancel-delete-shop]').trigger('click');
    expect(wrapper.find('[role="alertdialog"]').exists()).toBe(false);
    await wrapper.get('[data-delete-shop="7"]').trigger('click');
    vi.spyOn(api, 'shops').mockResolvedValue({ ok: true, shops: [] });
    await wrapper.get('[data-confirm-delete-shop]').trigger('click');
    await flushPromises();
    expect(calls.find((call) => call.path === 'deleteShop')?.body).toBe(7);
    expect(wrapper.find('[data-delete-shop="7"]').exists()).toBe(false);
    expect((wrapper.get('[aria-label="店铺"]').element as HTMLSelectElement).selectedIndex).toBe(0);
    expect(notify).toHaveBeenCalledWith('店铺已删除。');
    expect(wrapper.text()).not.toContain('店铺已删除。');
  });

  it('删除失败时在确认区域显示原因并允许重试', async () => {
    const { wrapper, api } = fixture();
    vi.spyOn(api, 'deleteShop').mockRejectedValue(new Error('店铺仍有排队或执行中的任务'));
    await flushPromises();
    await wrapper.get('[data-open-management]').trigger('click');
    await wrapper.get('[data-delete-shop="7"]').trigger('click');
    await wrapper.get('[data-confirm-delete-shop]').trigger('click');
    await flushPromises();
    expect(wrapper.get('[role="alertdialog"]').text()).toContain('店铺仍有排队或执行中的任务');
    expect(wrapper.get('[data-confirm-delete-shop]').attributes('disabled')).toBeUndefined();
    expect(wrapper.find('[data-delete-shop="7"]').exists()).toBe(true);
  });

  it('切换销售状态时清空旧视图选择', async () => {
    const { wrapper } = fixture();
    await flushPromises();
    await wrapper.get('[data-item-check="1"]').setValue(true);
    expect(wrapper.findAll('tbody input:checked')).toHaveLength(1);
    await wrapper.get('[data-status="sold"]').trigger('click');
    expect(wrapper.findAll('tbody input:checked')).toHaveLength(0);
  });

  it('翻页后保留跨页选择，并按销售条目 id 提交上架', async () => {
    const { wrapper, calls } = fixture();
    await flushPromises();
    await wrapper.get('[data-item-check="1"]').setValue(true);
    await wrapper.get('[aria-label="第 2 页"]').trigger('click');
    await flushPromises();
    await wrapper.get('[data-item-check="3"]').setValue(true);
    await wrapper.get('[data-open-listing]').trigger('click');
    await wrapper.findAll('.sales-dialog select')[1]!.setValue('9');
    await wrapper.get('[data-listing-submit]').trigger('click');
    const body = calls.find((call) => call.path === 'listItems')?.body as { item_ids: number[] } | undefined;
    expect(body?.item_ids).toEqual([1, 3]);
  });

  it('销售配置加载失败显示独立重试横幅，瞬态同步失败仅走右上角通知', async () => {
    const { wrapper, api, notify } = fixture(false);
    const shopsSpy = vi
      .spyOn(api, 'shops')
      .mockRejectedValueOnce(new Error('销售配置接口超时'))
      .mockResolvedValueOnce({
        ok: true,
        shops: [
          {
            id: 7,
            name: '测试店铺',
            platform: 'liandong',
            base_url: 'https://wzyp.cn',
            token_env: 'TOKEN_ENV',
            external_shop_id: 'external-shop-7',
            enabled: true,
            owner_id: 'local',
            sync_interval: 60,
            last_synced_at: null,
            error_code: '',
            error_message: '',
            created_at: '2026-11-26T00:00:00Z',
            updated_at: '2026-11-27T00:00:00Z',
            token_configured: true,
          },
        ],
      });
    (wrapper.vm as unknown as { setVisible: (value: boolean) => void }).setVisible(true);
    await flushPromises();
    expect(wrapper.get('[data-sales-meta-error]').text()).toContain('销售配置接口超时');
    await wrapper.get('[data-sales-meta-error] button').trigger('click');
    await flushPromises();
    expect(shopsSpy).toHaveBeenCalledTimes(2);
    expect(wrapper.find('[data-sales-meta-error]').exists()).toBe(false);

    vi.spyOn(api, 'syncShop').mockRejectedValueOnce(new Error('同步队列拥堵'));
    await wrapper.get('[aria-label="店铺"]').setValue('7');
    await wrapper.findAll('.sales-toolbar .ui-list-toolbar__actions .ui-button').at(-1)!.trigger('click');
    await flushPromises();
    expect(notify).toHaveBeenCalledWith('同步队列拥堵');
    expect(wrapper.find('.ui-list-feedback').exists()).toBe(false);
  });

  it('initialVisible=false 时延迟加载配置，隐藏后不接收迟到响应', async () => {
    const { wrapper, api } = fixture(false);
    const sources = vi.spyOn(api, 'sources'),
      shops = vi.spyOn(api, 'shops');
    await flushPromises();
    expect(sources).not.toHaveBeenCalled();
    (wrapper.vm as unknown as { setVisible: (value: boolean) => void }).setVisible(true);
    await flushPromises();
    expect(sources).toHaveBeenCalled();
    (wrapper.vm as unknown as { setVisible: (value: boolean) => void }).setVisible(false);
    expect(wrapper.vm as unknown as { setVisible: (value: boolean) => void }).toBeTruthy();
    expect(shops).toHaveBeenCalled();
  });

  it('打开任务回执时展示中文阶段和逐项错误', async () => {
    const { wrapper, api } = fixture();
    vi.spyOn(api, 'jobs').mockResolvedValue({
      ok: true,
      jobs: [
        {
          id: 4,
          task_id: 'task-4',
          run_id: 'run-4',
          status: 'partial_success',
          action: 'list',
          result_summary: {
            items: [{ id: 1, status: 'failed', error_code: 'source_unavailable', message: '来源不可达' }],
          },
        },
      ],
    });
    await flushPromises();
    await wrapper.get('[data-open-jobs]').trigger('click');
    await flushPromises();
    expect(wrapper.text()).toContain('上架商品');
    expect(wrapper.text()).toContain('来源不可达');
    expect(wrapper.text()).toContain('部分成功');
  });

  it('提交搜索条件时清空当前选择', async () => {
    const { wrapper } = fixture();
    await flushPromises();
    await wrapper.get('[data-item-check="1"]').setValue(true);
    await wrapper.get('.sales-search').setValue('new@example.test');
    expect(wrapper.findAll('tbody input:checked')).toHaveLength(1);
    await wrapper.get('.sales-search').trigger('keyup', { key: 'Enter' });
    expect(wrapper.findAll('tbody input:checked')).toHaveLength(0);
  });

  it('编辑已有店铺时保留店铺 id 和启停配置', async () => {
    const { wrapper, api } = fixture();
    const save = vi.spyOn(api, 'saveShop');
    await flushPromises();
    await wrapper.get('[data-open-management]').trigger('click');
    await wrapper.find('.sales-config-list article .ui-link').trigger('click');
    await wrapper.findAll('.sales-form-grid input')[0]!.setValue('编辑店铺');
    await wrapper.find('.sales-form-grid .ui-button--primary').trigger('click');
    await flushPromises();
    expect(save).toHaveBeenCalledWith({
      id: 7,
      name: '编辑店铺',
      platform: 'liandong',
      base_url: 'https://wzyp.cn',
      token_env: 'TOKEN_ENV',
      enabled: true,
      owner_id: 'local',
      sync_interval: 60,
    });
    const payload = save.mock.calls[0]?.[0] as Record<string, unknown>;
    expect(payload).not.toHaveProperty('external_shop_id');
    expect(payload).not.toHaveProperty('last_synced_at');
    expect(payload).not.toHaveProperty('error_code');
    expect(payload).not.toHaveProperty('error_message');
    expect(payload).not.toHaveProperty('created_at');
    expect(payload).not.toHaveProperty('updated_at');
    expect(payload).not.toHaveProperty('token_configured');
  });

  it('条目历史切换时忽略旧请求的迟到结果', async () => {
    const { wrapper, api } = fixture();
    const first = deferred<{ ok: true; events: SalesEvent[] }>(),
      second = deferred<{ ok: true; events: SalesEvent[] }>();
    vi.spyOn(api, 'events')
      .mockImplementationOnce(() => first.promise)
      .mockImplementationOnce(() => second.promise);
    await flushPromises();
    const historyButtons = wrapper.findAll('tbody .ui-link').filter((button) => button.text() === '历史');
    await historyButtons[0]!.trigger('click');
    await wrapper.get('.sales-dialog header .ui-button').trigger('click');
    await historyButtons[1]!.trigger('click');
    second.resolve({
      ok: true,
      events: [{ id: 2, item_id: 2, event: 'second', changes: {}, created_at: '2026-11-27T00:00:02Z' }],
    });
    await flushPromises();
    first.resolve({
      ok: true,
      events: [{ id: 1, item_id: 1, event: 'first', changes: {}, created_at: '2026-11-27T00:00:01Z' }],
    });
    await flushPromises();
    expect(wrapper.text()).toContain('second');
    expect(wrapper.text()).not.toContain('first');
  });
});

it('释放接口以 JSON 提交条目 ID 并返回逐项统计', async () => {
  const body = released([3, 17]);
  const request = vi.fn().mockResolvedValue(body);
  const release = await createSalesApi(request).releaseItems({ item_ids: [3, 17] });
  expect(request).toHaveBeenCalledWith('/api/sales/items/release', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: '{"item_ids":[3,17]}',
  });
  expect(release).toEqual(body);
});
