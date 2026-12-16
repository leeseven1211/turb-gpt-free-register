import { flushPromises } from '@vue/test-utils';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { deferred, fixture, item, released, response } from '../../../tests/support/sales/salesTestSupport';

afterEach(() => {
  document.body.replaceChildren();
  vi.restoreAllMocks();
});

describe('SalesPage 移出和批量回执', () => {
  it('移出弹窗明确库存前置条件和保留范围，取消不发请求', async () => {
    const { wrapper, calls } = fixture();
    await flushPromises();
    await wrapper.get('[data-release-item="1"]').trigger('click');
    const dialog = wrapper.get('[aria-labelledby="salesReleaseTitle"]');
    expect(dialog.text()).toContain('1 个销售条目');
    expect(dialog.text()).toContain('源账号');
    expect(dialog.text()).toContain('销售历史');
    expect(dialog.text()).toContain('归档状态');
    expect(dialog.text()).toContain('先撤回平台库存');
    expect(dialog.text()).toContain('成交或订单');
    expect(calls.filter((call) => call.path === 'release')).toEqual([]);

    await dialog.get('[data-cancel-release]').trigger('click');
    expect(wrapper.find('[aria-labelledby="salesReleaseTitle"]').exists()).toBe(false);
    expect(calls.filter((call) => call.path === 'release')).toEqual([]);
    expect(wrapper.find('[data-release-item="1"]').exists()).toBe(true);
  });

  it('行内移出仅提交当前销售条目，刷新列表和统计并保留其他勾选', async () => {
    const { wrapper, api, calls, notify } = fixture();
    await flushPromises();
    await wrapper.get('[data-item-check="1"]').setValue(true);
    await wrapper.get('[data-item-check="2"]').setValue(true);
    await wrapper.get('[data-release-item="2"]').trigger('click');
    vi.spyOn(api, 'list').mockResolvedValue(response([item(1)], 1, 29));
    await wrapper.get('[data-confirm-release]').trigger('click');
    await flushPromises();

    expect(calls.filter((call) => call.path === 'release')).toEqual([
      { path: 'release', body: { item_ids: [2] } },
    ]);
    expect(wrapper.find('[data-release-item="2"]').exists()).toBe(false);
    expect(
      wrapper.findAll('tbody input:checked').map((input) => input.attributes('data-item-check')),
    ).toEqual(['1']);
    expect(wrapper.get('[data-status="for_sale"] span').text()).toBe('29');
    expect(notify).toHaveBeenCalledWith('已移出贩卖区 1 项');
  });

  it('批量移出使用弹窗打开时的跨页选择', async () => {
    const { wrapper, calls } = fixture();
    await flushPromises();
    await wrapper.get('[data-item-check="1"]').setValue(true);
    await wrapper.get('[aria-label="第 2 页"]').trigger('click');
    await flushPromises();
    await wrapper.get('[data-item-check="3"]').setValue(true);
    await wrapper.get('[data-bulk-release]').trigger('click');
    expect(wrapper.get('[aria-labelledby="salesReleaseTitle"]').text()).toContain('2 个销售条目');

    await wrapper.get('[data-item-check="4"]').setValue(true);
    await wrapper.get('[data-confirm-release]').trigger('click');
    await flushPromises();
    expect(calls.filter((call) => call.path === 'release')).toEqual([
      { path: 'release', body: { item_ids: [1, 3] } },
    ]);
    expect(
      wrapper.findAll('tbody input:checked').map((input) => input.attributes('data-item-check')),
    ).toEqual(['4']);
  });

  it('部分移出失败只保留失败项供重试并展示逐项原因', async () => {
    const { wrapper, api, notify } = fixture();
    await flushPromises();
    const release = vi.spyOn(api, 'releaseItems').mockResolvedValueOnce({
      ok: true,
      items: [
        { id: 1, status: 'released' },
        {
          id: 2,
          status: 'failed',
          error_code: 'sales_release_inventory_present',
          message: '平台库存仍存在，请先撤回并确认',
        },
      ],
      total: 2,
      success_count: 1,
      failed_count: 1,
      released_count: 1,
    });
    await wrapper.get('[data-item-check="1"]').setValue(true);
    await wrapper.get('[data-item-check="2"]').setValue(true);
    await wrapper.get('[data-bulk-release]').trigger('click');
    vi.spyOn(api, 'list').mockResolvedValue(response([item(2)], 1, 29));
    await wrapper.get('[data-confirm-release]').trigger('click');
    await flushPromises();

    const banner = wrapper.get('[data-sales-batch-receipts]');
    expect(banner.text()).toContain('平台库存仍存在，请先撤回并确认');
    expect(banner.findAll('li')).toHaveLength(1);
    expect(
      wrapper.findAll('tbody input:checked').map((input) => input.attributes('data-item-check')),
    ).toEqual(['2']);
    expect(notify).toHaveBeenCalledWith('已移出贩卖区 1 项，失败 1 项');
    await wrapper.get('[data-bulk-release]').trigger('click');
    await wrapper.get('[data-confirm-release]').trigger('click');
    await flushPromises();
    expect(release.mock.calls).toEqual([[{ item_ids: [1, 2] }], [{ item_ids: [2] }]]);
    expect(wrapper.find('[data-sales-batch-receipts]').exists()).toBe(false);
  });

  it('请求网络失败时保留勾选及确认范围并允许重试', async () => {
    const { wrapper, api } = fixture();
    await flushPromises();
    const release = vi.spyOn(api, 'releaseItems').mockRejectedValueOnce(new TypeError('Failed to fetch'));
    await wrapper.get('[data-item-check="1"]').setValue(true);
    await wrapper.get('[data-bulk-release]').trigger('click');
    await wrapper.get('[data-confirm-release]').trigger('click');
    await flushPromises();

    const dialog = wrapper.get('[aria-labelledby="salesReleaseTitle"]');
    expect(dialog.get('[role="alert"]').text()).toContain('网络请求失败');
    expect(wrapper.findAll('tbody input:checked')).toHaveLength(1);
    await dialog.get('[data-confirm-release]').trigger('click');
    await flushPromises();
    expect(release.mock.calls).toEqual([[{ item_ids: [1] }], [{ item_ids: [1] }]]);
    expect(wrapper.find('[aria-labelledby="salesReleaseTitle"]').exists()).toBe(false);
  });

  it('移出请求等待回执时禁止重复提交、取消、遮罩和 Escape 关闭', async () => {
    const { wrapper, api } = fixture();
    await flushPromises();
    const pending = deferred<ReturnType<typeof released>>();
    const release = vi.spyOn(api, 'releaseItems').mockReturnValueOnce(pending.promise);
    await wrapper.get('[data-release-item="1"]').trigger('click');
    const dialog = wrapper.get('[aria-labelledby="salesReleaseTitle"]');
    const confirm = dialog.get('[data-confirm-release]');
    await Promise.all([confirm.trigger('click'), confirm.trigger('click')]);
    await dialog.get('[data-cancel-release]').trigger('click');
    await wrapper.get('.sales-modal-backdrop').trigger('click');
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
    await flushPromises();
    expect(confirm.attributes('disabled')).toBeDefined();
    expect(release).toHaveBeenCalledTimes(1);
    expect(wrapper.find('[aria-labelledby="salesReleaseTitle"]').exists()).toBe(true);

    pending.resolve(released([1]));
    await flushPromises();
    expect(wrapper.find('[aria-labelledby="salesReleaseTitle"]').exists()).toBe(false);
  });

  it('移出末页最后一项后回到有效页并刷新条目和统计', async () => {
    const { wrapper, api } = fixture(false);
    const list = vi.spyOn(api, 'list').mockImplementation(async (params) => {
      return response(params.page === 1 ? [item(1)] : [item(21)], params.page, 21);
    });
    (wrapper.vm as unknown as { setVisible: (value: boolean) => void }).setVisible(true);
    await flushPromises();
    await wrapper.get('[aria-label="第 2 页"]').trigger('click');
    await flushPromises();
    await wrapper.get('[data-release-item="21"]').trigger('click');
    list.mockImplementation(async (params) => {
      return response(params.page === 1 ? [item(1)] : [], params.page, 20);
    });
    await wrapper.get('[data-confirm-release]').trigger('click');
    await flushPromises();

    expect(list.mock.calls.map(([params]) => params.page)).toEqual([1, 2, 2, 1]);
    expect(wrapper.get('[aria-current="page"]').attributes('aria-label')).toBe('第 1 页');
    expect(wrapper.find('[data-release-item="1"]').exists()).toBe(true);
    expect(wrapper.get('[data-status="all"] span').text()).toBe('20');
  });

  it('仅内联展示失败回执且支持关闭，全部成功仅走右上角通知', async () => {
    const { wrapper, calls, api, notify } = fixture();
    await flushPromises();
    await wrapper.get('[data-item-check="1"]').setValue(true);
    await wrapper.get('[data-item-check="2"]').setValue(true);
    vi.spyOn(api, 'changeStatus').mockResolvedValueOnce({
      ok: true,
      items: [
        { id: 2, status: 'listed' },
        { id: 1, status: 'failed', error_code: 'source_unavailable', message: '来源不可达' },
      ],
      total: 2,
      success_count: 1,
      failed_count: 1,
    });
    await wrapper.get('[data-bulk-status="listed"]').trigger('click');
    await flushPromises();
    const banner = wrapper.get('[data-sales-batch-receipts]');
    expect(notify.mock.calls).toEqual([['已完成 1 项，失败 1 项']]);
    expect(banner.text()).toContain('来源不可达');
    expect(banner.text()).not.toContain('#2 · listed');
    expect(wrapper.findAll('tbody input:checked')).toHaveLength(1);
    expect(calls.some((call) => call.path === 'status')).toBe(false);
    await wrapper.get('[data-dismiss-receipts]').trigger('click');
    expect(wrapper.find('[data-sales-batch-receipts]').exists()).toBe(false);

    vi.spyOn(api, 'changeStatus').mockResolvedValueOnce({
      ok: true,
      items: [{ id: 1, status: 'listed' }],
      total: 1,
      success_count: 1,
      failed_count: 0,
    });
    await wrapper.get('[data-bulk-status="listed"]').trigger('click');
    await flushPromises();
    expect(notify).toHaveBeenCalledWith('已更新 1 项');
    expect(wrapper.find('[data-sales-batch-receipts]').exists()).toBe(false);
  });
});
