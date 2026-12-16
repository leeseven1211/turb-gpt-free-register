import { request as defaultRequest } from './client';
import type { components } from './sales-schema';

export type SalesStatus = components['schemas']['SalesStatus'];
export type SalesSyncStatus = components['schemas']['SalesSyncStatus'];
export type SalesItem = components['schemas']['SalesItem'];
export type SalesListResponse = components['schemas']['SalesListResponse'];
export type SalesSource = components['schemas']['SalesSource'];
export type SalesShop = components['schemas']['SalesShop'];
export type SalesProduct = components['schemas']['SalesProduct'];
export type SalesEvent = components['schemas']['SalesEvent'];
export type SalesReceipt = components['schemas']['SalesReceipt'];
export type SalesBatchResponse = components['schemas']['SalesBatchResponse'];
export type SalesReleaseResponse = components['schemas']['SalesReleaseResponse'];
export type SalesAcceptedResponse = components['schemas']['SalesAcceptedResponse'];
export interface SalesApi {
  list(params: SalesListParams): Promise<SalesListResponse>;
  sources(): Promise<components['schemas']['SalesSourcesResponse']>;
  shops(): Promise<components['schemas']['SalesShopsResponse']>;
  products(shopId: number): Promise<components['schemas']['SalesProductsResponse']>;
  addItems(body: components['schemas']['SalesAddRequest']): Promise<SalesBatchResponse>;
  changeStatus(body: components['schemas']['SalesStatusChangeRequest']): Promise<SalesBatchResponse>;
  releaseItems(body: components['schemas']['SalesReleaseRequest']): Promise<SalesReleaseResponse>;
  listItems(body: components['schemas']['SalesListSubmitRequest']): Promise<SalesAcceptedResponse>;
  checkShop(shopId: number): Promise<components['schemas']['SalesCheckShopResponse']>;
  syncShop(shopId: number, requestKey?: string): Promise<SalesAcceptedResponse>;
  jobs(): Promise<components['schemas']['SalesJobsResponse']>;
  events(itemId: number): Promise<components['schemas']['SalesEventsResponse']>;
  saveSource(body: Partial<SalesSource>): Promise<components['schemas']['SalesSourceSaveResponse']>;
  saveShop(body: Partial<SalesShop>): Promise<components['schemas']['SalesShopSaveResponse']>;
  deleteShop(shopId: number): Promise<components['schemas']['SalesShopDeleteResponse']>;
}
export type SalesJob = components['schemas']['SalesJob'];
export interface SalesListParams {
  page: number;
  page_size: number;
  status?: string;
  shop_id?: number | null;
  source_id?: string;
  q?: string;
}
type Requester = (path: string, options?: RequestInit) => Promise<unknown>;
function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('销售接口返回格式无效');
  return value as Record<string, unknown>;
}
function ok<T>(value: unknown, key?: string): T {
  const body = object(value);
  if (body.ok !== true) throw new Error(typeof body.error === 'string' ? body.error : '销售接口返回失败');
  if (key && !Array.isArray(body[key])) throw new Error('销售接口返回格式无效');
  return body as unknown as T;
}
function json(body: unknown): RequestInit {
  return { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) };
}
export function createSalesApi(request: Requester = defaultRequest): SalesApi {
  return {
    async list(params) {
      return ok<SalesListResponse>(
        await request(
          `/api/sales/items?${new URLSearchParams(
            Object.entries(params)
              .filter(([, value]) => value !== undefined && value !== null && value !== '')
              .map(([key, value]) => [key, String(value)]),
          )}`,
        ),
      );
    },
    async sources() {
      return ok(await request('/api/sales/sources'), 'sources') as { ok: true; sources: SalesSource[] };
    },
    async shops() {
      return ok(await request('/api/sales/shops'), 'shops') as { ok: true; shops: SalesShop[] };
    },
    async products(shopId) {
      return ok(await request(`/api/sales/shops/${encodeURIComponent(shopId)}/products`), 'products') as {
        ok: true;
        products: SalesProduct[];
      };
    },
    async addItems(body) {
      return ok(await request('/api/sales/items/add', json(body)), 'items') as SalesBatchResponse;
    },
    async changeStatus(body) {
      return ok(await request('/api/sales/items/status', json(body)), 'items') as SalesBatchResponse;
    },
    async releaseItems(body) {
      return ok<SalesReleaseResponse>(await request('/api/sales/items/release', json(body)), 'items');
    },
    async listItems(body) {
      return ok((await request('/api/sales/list', json(body))) as unknown) as SalesAcceptedResponse;
    },
    async checkShop(shopId) {
      return ok(await request(`/api/sales/shops/${encodeURIComponent(shopId)}/check`, json({}))) as {
        ok: true;
        shop: SalesShop;
        capabilities: Record<string, unknown>;
        product_count: number;
        external_shop_id: string;
      };
    },
    async syncShop(shopId, requestKey) {
      return ok(
        await request(
          `/api/sales/shops/${encodeURIComponent(shopId)}/sync`,
          json(requestKey ? { request_key: requestKey } : {}),
        ),
      ) as SalesAcceptedResponse;
    },
    async jobs() {
      return ok(await request('/api/sales/jobs'), 'jobs') as { ok: true; jobs: SalesJob[] };
    },
    async events(itemId) {
      return ok(await request(`/api/sales/items/${encodeURIComponent(itemId)}/events`), 'events') as {
        ok: true;
        events: SalesEvent[];
      };
    },
    async saveSource(body) {
      return ok(await request('/api/sales/sources', json(body))) as { ok: true; source: SalesSource };
    },
    async saveShop(body) {
      return ok(await request('/api/sales/shops', json(body))) as { ok: true; shop: SalesShop };
    },
    async deleteShop(shopId) {
      return ok(await request(`/api/sales/shops/${encodeURIComponent(shopId)}`, { method: 'DELETE' })) as {
        ok: true;
        shop_id: number;
        deleted: boolean;
        archived: boolean;
      };
    },
  };
}
