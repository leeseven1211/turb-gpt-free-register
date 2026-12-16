import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, describe, expect, it } from 'vitest';
import { createSalesApi, type SalesItem } from '../../api/sales';
import SalesPage from './SalesPage.vue';

const wrappers: ReturnType<typeof mount>[] = [];
function item(id: number): SalesItem {
  return {
    id,
    source_id: 'local',
    account_id: id + 1000,
    email: `sales-${id}@example.test`,
    plan: 'Free',
    status: 'for_sale',
    shop_id: null,
    product_id: null,
    shop_name: '',
    product_name: '',
    external_inventory_id: '',
    order_ref: '',
    order_amount: null,
    currency: 'CNY',
    channel: '',
    price: null,
    sold_at: null,
    paid_at: null,
    note: '',
    listed_at: null,
    archived: false,
    archive_pending: false,
    sync_status: 'idle',
    error_code: '',
    error_message: '',
    created_at: '2026-11-27T00:00:00Z',
    updated_at: '2026-11-27T00:00:00Z',
  };
}
async function setup() {
  const calls: URL[] = [];
  const api = createSalesApi(async (path) => {
    const url = new URL(path, 'http://localhost');
    calls.push(url);
    if (url.pathname === '/api/sales/items') {
      const page = Number(url.searchParams.get('page'));
      return {
        ok: true,
        items: page === 1 ? [item(101), item(102)] : [item(201), item(202)],
        total: 60,
        page,
        page_size: Number(url.searchParams.get('page_size')),
        counts: { all: 60, for_sale: 60, listed: 0, sold: 0 },
      };
    }
    if (url.pathname === '/api/sales/sources')
      return {
        ok: true,
        sources: [
          { id: 'local', name: '本地', kind: 'local', base_url: '', auth_env: '', enabled: true },
          {
            id: 'oracle',
            name: 'Oracle',
            kind: 'remote',
            base_url: 'https://example.test',
            auth_env: 'AUTH_ENV',
            enabled: true,
          },
        ],
      };
    if (url.pathname === '/api/sales/shops')
      return {
        ok: true,
        shops: [
          {
            id: 7,
            name: '测试店铺',
            platform: 'liandong',
            base_url: 'https://example.test',
            token_env: 'TOKEN_ENV',
            external_shop_id: 'shop-7',
            enabled: true,
            owner_id: 'local',
            sync_interval: 60,
            last_synced_at: null,
            error_code: '',
            error_message: '',
          },
        ],
      };
    if (url.pathname === '/api/sales/shops/7/products') return { ok: true, products: [] };
    throw new Error(`测试禁止未声明请求 ${url.pathname}`);
  });
  const wrapper = mount(SalesPage, { attachTo: document.body, props: { api } });
  wrappers.push(wrapper);
  await flushPromises();
  return { wrapper, calls, reads: () => calls.filter((url) => url.pathname === '/api/sales/items') };
}
afterEach(() => {
  wrappers.splice(0).forEach((wrapper) => wrapper.unmount());
});

describe('贩卖区筛选和分页', () => {
  it('输入草稿保留当前页和跨页选择，回车一次提交首页查询', async () => {
    const { wrapper, calls, reads } = await setup();
    expect(reads().map((url) => url.pathname + url.search)).toEqual(['/api/sales/items?page=1&page_size=20']);
    await wrapper.get('[data-item-check="101"]').setValue(true);
    await wrapper.get('[aria-label="第 2 页"]').trigger('click');
    await flushPromises();
    await wrapper.get('[data-item-check="201"]').setValue(true);
    expect(wrapper.get('[aria-label="选中销售条目批量操作"]').text()).toContain('已选 2 项');
    calls.length = 0;
    await wrapper.get('[aria-label="搜索销售条目"]').setValue('order-42');
    await flushPromises();
    expect(reads()).toHaveLength(0);
    expect(wrapper.get('[aria-label="选中销售条目批量操作"]').text()).toContain('已选 2 项');
    expect((wrapper.get('[aria-label="跳转页码"]').element as HTMLInputElement).value).toBe('2');
    expect(wrapper.find('[data-item-check="201"]').exists()).toBe(true);
    await wrapper.get('[aria-label="搜索销售条目"]').trigger('keyup', { key: 'Enter' });
    await flushPromises();
    expect(reads()).toHaveLength(1);
    expect(Object.fromEntries(reads()[0]!.searchParams)).toEqual({
      page: '1',
      page_size: '20',
      q: 'order-42',
    });
    expect(wrapper.find('[aria-label="选中销售条目批量操作"]').exists()).toBe(false);
    expect(wrapper.get('[aria-current="page"]').attributes('aria-label')).toBe('第 1 页');
  });

  it('第二页改条数只读取新条数的首页，并保留跨页选择', async () => {
    const { wrapper, calls, reads } = await setup();
    await wrapper.get('[data-item-check="101"]').setValue(true);
    await wrapper.get('[aria-label="第 2 页"]').trigger('click');
    await flushPromises();
    await wrapper.get('[data-item-check="201"]').setValue(true);
    calls.length = 0;
    await wrapper.get('[aria-label="每页条数"]').setValue('50');
    await flushPromises();
    expect(reads().map((url) => Object.fromEntries(url.searchParams))).toEqual([
      { page: '1', page_size: '50' },
    ]);
    expect(wrapper.get('[aria-label="选中销售条目批量操作"]').text()).toContain('已选 2 项');
    expect((wrapper.get('[data-item-check="101"]').element as HTMLInputElement).checked).toBe(true);
  });

  it('来源和店铺变化各提交一次首页请求，保留其他条件并清空选择', async () => {
    const { wrapper, calls, reads } = await setup();
    await wrapper.get('[aria-label="第 2 页"]').trigger('click');
    await flushPromises();
    await wrapper.get('[data-item-check="201"]').setValue(true);
    calls.length = 0;
    await wrapper.get('[aria-label="账号来源"]').setValue('oracle');
    await flushPromises();
    expect(reads()).toHaveLength(1);
    expect(Object.fromEntries(reads()[0]!.searchParams)).toEqual({
      page: '1',
      page_size: '20',
      source_id: 'oracle',
    });
    expect(wrapper.find('[aria-label="选中销售条目批量操作"]').exists()).toBe(false);
    await wrapper.get('[data-item-check="101"]').setValue(true);
    calls.length = 0;
    await wrapper.get('[aria-label="店铺"]').setValue('7');
    await flushPromises();
    expect(reads()).toHaveLength(1);
    expect(Object.fromEntries(reads()[0]!.searchParams)).toEqual({
      page: '1',
      page_size: '20',
      source_id: 'oracle',
      shop_id: '7',
    });
    expect(wrapper.find('[aria-label="选中销售条目批量操作"]').exists()).toBe(false);
    expect(calls.filter((url) => url.pathname === '/api/sales/shops/7/products')).toHaveLength(1);
  });

  it('刷新、翻页和立即筛选只使用已提交搜索，输入草稿保留到回车', async () => {
    const { wrapper, calls, reads } = await setup();
    const search = wrapper.get<HTMLInputElement>('[aria-label="搜索销售条目"]');
    await search.setValue('order-42');
    await search.trigger('keyup', { key: 'Enter' });
    await flushPromises();
    calls.length = 0;

    await search.setValue('order-43');
    await wrapper.get('[data-sales-refresh]').trigger('click');
    await flushPromises();
    await wrapper.get('[aria-label="第 2 页"]').trigger('click');
    await flushPromises();
    await wrapper.get('[aria-label="账号来源"]').setValue('oracle');
    await flushPromises();
    await wrapper.get('[aria-label="店铺"]').setValue('7');
    await flushPromises();
    await wrapper.get('[data-status="listed"]').trigger('click');
    await flushPromises();
    expect(search.element.value).toBe('order-43');
    expect(reads().at(-1)?.search).toBe(
      '?page=1&page_size=20&status=listed&shop_id=7&source_id=oracle&q=order-42',
    );
    expect(reads().map((url) => Object.fromEntries(url.searchParams))).toEqual([
      { page: '1', page_size: '20', q: 'order-42' },
      { page: '2', page_size: '20', q: 'order-42' },
      { page: '1', page_size: '20', source_id: 'oracle', q: 'order-42' },
      { page: '1', page_size: '20', source_id: 'oracle', shop_id: '7', q: 'order-42' },
      { page: '1', page_size: '20', source_id: 'oracle', shop_id: '7', status: 'listed', q: 'order-42' },
    ]);

    calls.length = 0;
    await search.trigger('keyup', { key: 'Enter' });
    await flushPromises();
    expect(reads().map((url) => Object.fromEntries(url.searchParams))).toEqual([
      { page: '1', page_size: '20', source_id: 'oracle', shop_id: '7', status: 'listed', q: 'order-43' },
    ]);
  });

  it('回车再次提交相同搜索时刷新首页并保留跨页选择', async () => {
    const { wrapper, calls, reads } = await setup();
    const search = wrapper.get('[aria-label="搜索销售条目"]');
    await search.setValue('order-42');
    await search.trigger('keyup', { key: 'Enter' });
    await flushPromises();
    await wrapper.get('[data-item-check="101"]').setValue(true);
    await wrapper.get('[aria-label="第 2 页"]').trigger('click');
    await flushPromises();
    await wrapper.get('[data-item-check="201"]').setValue(true);
    calls.length = 0;

    await search.trigger('keyup', { key: 'Enter' });
    await flushPromises();
    expect(reads().map((url) => Object.fromEntries(url.searchParams))).toEqual([
      { page: '1', page_size: '20', q: 'order-42' },
    ]);
    expect(wrapper.get('[aria-label="选中销售条目批量操作"]').text()).toContain('已选 2 项');
    expect(wrapper.get<HTMLInputElement>('[data-item-check="101"]').element.checked).toBe(true);
  });
});
