import type { SalesApi, SalesListResponse } from './sales';

export interface SalesListReadQuery {
  page: number;
  pageSize: number;
  filters: {
    status: string;
    shopId: number | null;
    sourceId: string;
    q: string;
  };
}

export function readSalesListPage(
  api: Pick<SalesApi, 'list'>,
  query: SalesListReadQuery,
): Promise<SalesListResponse> {
  const { status, shopId, sourceId, q } = query.filters;
  return api.list({
    page: query.page,
    page_size: query.pageSize,
    status,
    shop_id: shopId,
    source_id: sourceId,
    q,
  });
}
