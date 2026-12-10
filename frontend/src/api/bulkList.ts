import type { BulkApi, BulkRecord } from './bulk';

export interface BulkListQuery {
  cursor?: string;
  q?: string;
  operation?: string;
  state?: string;
  created_from?: string;
  created_to?: string;
}

function dateBoundary(value: string, followingDay: boolean) {
  const date = new Date(`${value}T00:00:00`);
  const [year, month, day] = value.split('-').map(Number);
  if (
    !/^\d{4}-\d{2}-\d{2}$/.test(value) ||
    date.getFullYear() !== year ||
    date.getMonth() + 1 !== month ||
    date.getDate() !== day
  ) {
    throw new Error('创建日期无效，请调整筛选条件');
  }
  // 使用本地日历的次日零点，包含整天并兼容夏令时切换。
  if (followingDay) date.setDate(date.getDate() + 1);
  return date.toISOString();
}

function queryFor(nav: BulkListQuery) {
  const query = new URLSearchParams({ page_size: '20' });
  if (nav.cursor) query.set('cursor', nav.cursor);
  if (nav.q) query.set('q', nav.q);
  if (nav.operation) query.set('operation_key[]', nav.operation);
  if (nav.state) query.set('control_state[]', nav.state);
  if (nav.created_from) query.set('created_from', dateBoundary(nav.created_from, false));
  if (nav.created_to) query.set('created_before', dateBoundary(nav.created_to, true));
  return query;
}

export function requestBulkList(api: BulkApi, query: BulkListQuery, signal: AbortSignal) {
  return api.request(`/batches?${queryFor(query)}`, { method: 'GET', signal });
}

function record(value: unknown): BulkRecord {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('批次列表响应格式无效');
  return value as BulkRecord;
}

export function readBulkPage(response: unknown) {
  const data = record(response);
  if (!Array.isArray(data.items)) throw new Error('批次列表响应格式无效');
  const items = data.items.map((value: unknown): BulkRecord & { id: string } => {
    const row = record(value);
    const id = Number.isSafeInteger(row.id) ? String(row.id) : row.id;
    if (typeof id !== 'string' || !/^[1-9]\d*$/.test(id)) throw new Error('批次编号无效');
    return { ...row, id };
  });
  const cursor = data.next_cursor ?? (data.page == null ? null : record(data.page).next_cursor);
  if (cursor != null && typeof cursor !== 'string') throw new Error('批次分页响应格式无效');
  const summary = data.summary == null ? {} : record(data.summary);
  return { items, summary, nextCursor: cursor || null };
}
