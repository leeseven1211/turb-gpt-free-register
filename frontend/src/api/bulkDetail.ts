import { bulkId, type BulkApi, type BulkId, type BulkRecord } from './bulk';

interface BulkBatchScope {
  batchId?: BulkId;
  roundId?: BulkId;
}

interface BulkTargetQuery extends BulkBatchScope {
  cursor?: string;
  resultState?: string;
  q?: string;
}

function batchPath(batchId: BulkBatchScope['batchId']): string {
  return `/batches/${bulkId(batchId)}`;
}

function resultQuery(roundId: BulkBatchScope['roundId']): URLSearchParams {
  const params = new URLSearchParams({ view: roundId ? 'round' : 'current' });
  if (roundId) params.set('round_id', bulkId(roundId));
  return params;
}

export function requestBulkBatchDetail(api: BulkApi, scope: BulkBatchScope, signal: AbortSignal) {
  return api.request(`${batchPath(scope.batchId)}?${resultQuery(scope.roundId)}`, { signal });
}

export function requestBulkBatchTargets<T = BulkRecord>(
  api: BulkApi,
  query: BulkTargetQuery,
  signal: AbortSignal,
) {
  const params = resultQuery(query.roundId);
  params.set('page_size', '50');
  if (query.cursor) params.set('cursor', query.cursor);
  if (query.resultState) params.set('state[]', query.resultState);
  if (query.q) params.set('q', query.q);
  return api.request<T>(`${batchPath(query.batchId)}/targets?${params}`, { signal });
}

export function requestBulkBatchReport(api: BulkApi, scope: BulkBatchScope, signal: AbortSignal) {
  return api.request(`${batchPath(scope.batchId)}/report?${resultQuery(scope.roundId)}`, { signal });
}

export function requestBulkBatchRounds<T = BulkRecord>(
  api: BulkApi,
  batchId: BulkBatchScope['batchId'],
  cursor: string,
  signal: AbortSignal,
) {
  const params = new URLSearchParams({ page_size: '20', cursor });
  return api.request<T>(`${batchPath(batchId)}/rounds?${params}`, { signal });
}
