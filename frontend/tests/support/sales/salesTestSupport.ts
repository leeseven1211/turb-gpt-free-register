import { mount } from '@vue/test-utils';
import { vi } from 'vitest';
import type { SalesApi, SalesItem, SalesListResponse } from '../../../src/api/sales';
import SalesPage from '../../../src/features/sales/SalesPage.vue';

export function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: Error) => void;
  const promise = new Promise<T>((done, fail) => {
    resolve = done;
    reject = fail;
  });
  return { promise, resolve, reject };
}
export const item = (id: number, accountId = id): SalesItem => ({
  id,
  source_id: 'local',
  account_id: accountId,
  email: `account-${accountId}@example.test`,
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
});
export function response(rows: SalesItem[], page = 1, total = 30): SalesListResponse {
  return {
    ok: true,
    items: rows,
    total,
    page,
    page_size: 20,
    counts: { all: total, for_sale: total, listed: 0, sold: 0 },
  };
}
export function released(ids: number[]) {
  return {
    ok: true as const,
    items: ids.map((id) => ({ id, status: 'released', error_code: '', message: '' })),
    total: ids.length,
    success_count: ids.length,
    failed_count: 0,
    released_count: ids.length,
  };
}
export function createFixtureApi() {
  const calls: { path: string; body?: unknown }[] = [];
  const api: SalesApi = {
    async list(params) {
      calls.push({ path: 'list', body: params });
      return response(params.page === 1 ? [item(1), item(2)] : [item(3), item(4)], params.page);
    },
    async sources() {
      return {
        ok: true,
        sources: [
          {
            id: 'local',
            name: '本地',
            kind: 'local',
            base_url: '',
            auth_env: '',
            enabled: true,
            created_at: '2026-11-26T00:00:00Z',
            updated_at: '2026-11-27T00:00:00Z',
            auth_configured: true,
          },
        ],
      };
    },
    async shops() {
      return {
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
            last_synced_at: '2026-11-27T00:00:00Z',
            error_code: 'shop_timeout',
            error_message: '上次同步超时',
            created_at: '2026-11-26T00:00:00Z',
            updated_at: '2026-11-27T00:00:00Z',
            token_configured: true,
          },
        ],
      };
    },
    async products() {
      return {
        ok: true,
        products: [
          {
            id: 9,
            shop_id: 7,
            external_product_id: 'p',
            goods_key: 'goods',
            name: '测试商品',
            status: 'available',
            price: 20,
          },
        ],
      };
    },
    async addItems(body) {
      calls.push({ path: 'add', body });
      return { ok: true, items: [], total: 0, success_count: 0, failed_count: 0 };
    },
    async changeStatus(body) {
      calls.push({ path: 'status', body });
      return { ok: true, items: [], total: 0, success_count: 0, failed_count: 0 };
    },
    async releaseItems(body) {
      calls.push({ path: 'release', body });
      return released(body.item_ids);
    },
    async listItems(body) {
      calls.push({ path: 'listItems', body });
      return { ok: true, accepted: true, task_id: 't', run_id: 'r', status: 'queued' };
    },
    async checkShop() {
      return {
        ok: true,
        shop: {
          id: 7,
          name: '测试店铺',
          platform: 'liandong',
          base_url: 'https://wzyp.cn',
          token_env: 'TOKEN_ENV',
          external_shop_id: 'external-shop-7',
          enabled: true,
          owner_id: 'local',
          sync_interval: 60,
          last_synced_at: '2026-11-27T00:00:00Z',
          error_code: 'shop_timeout',
          error_message: '上次同步超时',
          created_at: '2026-11-26T00:00:00Z',
          updated_at: '2026-11-27T00:00:00Z',
          token_configured: true,
        },
        capabilities: {},
        product_count: 0,
        external_shop_id: 'external-shop-7',
      };
    },
    async syncShop() {
      return { ok: true, accepted: true, task_id: 't', run_id: 'r', status: 'queued' };
    },
    async jobs() {
      return { ok: true, jobs: [] };
    },
    async events() {
      return { ok: true, events: [] };
    },
    async saveSource() {
      return {
        ok: true,
        source: {
          id: 'oracle',
          name: 'Oracle',
          kind: 'remote',
          base_url: 'https://example.test',
          auth_env: 'AUTH_ENV',
          enabled: true,
        },
      };
    },
    async saveShop() {
      return {
        ok: true,
        shop: {
          id: 7,
          name: '测试店铺',
          platform: 'liandong',
          base_url: 'https://wzyp.cn',
          token_env: 'TOKEN_ENV',
          external_shop_id: 'external-shop-7',
          enabled: true,
          owner_id: 'local',
          sync_interval: 60,
          last_synced_at: '2026-11-27T00:00:00Z',
          error_code: 'shop_timeout',
          error_message: '上次同步超时',
          created_at: '2026-11-26T00:00:00Z',
          updated_at: '2026-11-27T00:00:00Z',
          token_configured: true,
        },
      };
    },
    async deleteShop(shopId) {
      calls.push({ path: 'deleteShop', body: shopId });
      return { ok: true, shop_id: shopId, deleted: true, archived: false };
    },
  };
  return { api, calls };
}

export function fixture(initialVisible = true) {
  const { api, calls } = createFixtureApi();
  const notify = vi.fn();
  const wrapper = mount(SalesPage, { attachTo: document.body, props: { api, initialVisible, notify } });
  return { wrapper, calls, api, notify };
}
