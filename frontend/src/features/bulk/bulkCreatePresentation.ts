import type { BulkApiError } from '../../api/bulk';
import { accountScopeLabel, type AccountQueryAdapter, type AccountQuerySpec } from '../accounts/queryAdapter';
import {
  accountFilters,
  facetOptionGroups,
  filterChips,
  type AccountFacetOption,
  type AccountFilterKey,
} from '../accounts/filterDefinitions';
import type { BulkCatalog, BulkDraft, BulkOperation, BulkRecord } from './contracts';

export interface Selection extends BulkRecord {
  id: string;
  state?: string;
  status?: string;
  target_count?: number;
  total_count?: number;
  selection_revision?: number;
  request_parameters?: BulkRecord;
  parameters?: BulkRecord;
  config_revision?: string;
  error_code?: string;
  error?: { message?: string };
  error_detail?: { message?: string };
}

export type FacetOption = AccountFacetOption;
export type Facets = Record<string, FacetOption[]>;

export const draftKey = 'turb_bulk_draft_v1';
export const selectionKey = 'turb_bulk_selection_v1';
export const scopeReviewHint = '原筛选条件已停用，请调整或清空条件后再创建批次。';

export const clone = <T>(value: T): T => JSON.parse(JSON.stringify(value));
export const record = (value: unknown): BulkRecord =>
  value && typeof value === 'object' && !Array.isArray(value) ? (value as BulkRecord) : {};
export const aborted = (value: unknown) => record(value).name === 'AbortError';

export function defaultBulkDraft(adapter: AccountQueryAdapter): BulkDraft {
  return {
    name: '',
    operation_key: 'plan_check',
    query: adapter.normalize(),
    source: null,
    parameters: {},
    max_concurrency: 10,
  };
}

export function normalizedBulkDraft(
  adapter: AccountQueryAdapter,
  raw: unknown,
): { draft: BulkDraft; limited: boolean } {
  const value = record(raw),
    query = adapter.normalize(record(value.query));
  const source = value.source && typeof value.source === 'object' ? clone(value.source as BulkRecord) : null;
  const limited = !source && Boolean(value.limit || query.limit);
  // 恢复旧草稿时，不能把已经失效的筛选条件静默变成全部账号。
  const removedFilter = Object.entries(record(record(value.query).filters)).some(
    ([key, entry]) =>
      !Object.hasOwn(query.filters, key) && (Array.isArray(entry) ? entry.length > 0 : !!entry),
  );
  const review = !source && (removedFilter || value.requiresScopeReview === true);
  return {
    limited,
    draft: {
      ...defaultBulkDraft(adapter),
      name: String(value.name || ''),
      operation_key: String(value.operation_key || 'plan_check'),
      query: adapter.normalize({ ...query, limit: null }),
      ...(review ? { requiresScopeReview: true } : {}),
      source,
      parameters: {},
      max_concurrency: Number(value.max_concurrency ?? 10),
    },
  };
}

export function hasSelectionOverrides(value: Selection | null, operationKey: string) {
  return [value?.request_parameters, value?.parameters].some((parameters) =>
    Object.keys(parameters || {}).some(
      (key) => key !== 'timezone_offset_min' || operationKey !== 'plan_check',
    ),
  );
}

export function formatBulkCreateFailure(value: unknown, prefix = '') {
  const failure = value as Partial<BulkApiError>;
  return (
    prefix +
    (failure.message || String(value)) +
    (failure.code ? `（${failure.code}）` : '') +
    (failure.status === 401 ? '，请重新登录后返回，草稿与请求身份已保留。' : '')
  );
}

export function computeScopeLabel(draft: BulkDraft) {
  const { source, query } = draft;
  if (source?.kind === 'ids') return `已选 ${(source.ids as unknown[]).length} 个账号`;
  if (source?.kind === 'batch_targets') return `批次 #${source.batch_id} 的固定名单`;
  const labels = [];
  if (query.plus_scope !== 'all') labels.push(accountScopeLabel(query.archived, query.plus_scope));
  if (query.filters.email) labels.push(`邮箱含「${query.filters.email}」`);
  return labels.join('，') || '按当前筛选';
}

export function computeCreateSummary(creating: boolean, selectionState: string, count: number | null) {
  return creating
    ? '正在固定账号范围…'
    : selectionState === 'ready'
      ? '账号范围已固定'
      : count === 0
        ? '没有匹配账号'
        : '匹配账号数量';
}

export function computeCreateHint(
  creating: boolean,
  selectionState: string,
  count: number | null,
  source: BulkRecord | null,
  matched: number | null,
) {
  return creating
    ? '正在准备本批次，请稍候'
    : selectionState === 'ready'
      ? '将使用这份固定名单创建批次'
      : count === 0
        ? '请调整账号筛选条件'
        : source?.kind === 'batch_targets'
          ? '创建时沿用原批次固定名单'
          : source?.kind === 'ids'
            ? '将使用已选账号创建批次'
            : matched == null
              ? '正在统计，创建时会核对最终数量'
              : `当前条件匹配 ${matched} 个账号，将全部执行`;
}

export function computeAvailabilityWarning(operation: BulkOperation | undefined) {
  return operation?.availability?.available === false
    ? `当前设置不可用：${operation.availability.reason || record(operation.availability).reason_code || '请检查配置'}。请到配置页调整。`
    : '';
}

export function computeFilterOptionGroups(
  key: AccountFilterKey,
  catalog: BulkCatalog | null,
  facets: Facets,
  query: AccountQuerySpec,
  facetLabel: (group: string, value: string) => string,
) {
  const column = accountFilters.find((entry) => entry.key === key);
  if (!column || column.kind !== 'enum') return [];
  const fields = catalog?.query_schema?.fields,
    definition = Array.isArray(fields) ? fields.map(record).find((field) => field.key === key) : undefined;
  const configured = definition?.options ?? definition?.enum ?? definition?.values;
  const liveRows = facets[key];
  const rows =
    key === 'promotion' ? (liveRows ?? []) : (liveRows ?? (Array.isArray(configured) ? configured : []));
  const configuredOnly = key !== 'promotion' && liveRows == null && Array.isArray(configured);
  const normalizeEntry = (entry: unknown): FacetOption => {
    const row = typeof entry === 'object' && entry ? (entry as FacetOption) : { value: String(entry) };
    return {
      ...row,
      value: String(row.value),
      count: row.count == null ? (configuredOnly ? 1 : 0) : Number(row.count),
    };
  };
  const source: Record<string, FacetOption[]> =
    key === 'promotion' ? { promotion: rows.map(normalizeEntry) } : { [key]: rows.map(normalizeEntry) };
  return facetOptionGroups(query, source, column, facetLabel);
}

export function computeQueryChips(
  query: AccountQuerySpec,
  facetLabel: (group: string, value: string) => string,
  facets: Facets,
) {
  const result: { key: string; label: string; removeLabel: string; title: string }[] = filterChips(
    query,
    facetLabel,
    facets,
  );
  if (query.q)
    result.push({ key: 'q', label: `搜索：${query.q}`, removeLabel: '清除高级搜索', title: query.q });
  if (query.archived !== '0')
    result.push({
      key: 'archived',
      label: query.archived === 'only' ? '仅归档账号' : '含归档账号',
      removeLabel: '清除归档筛选',
      title: '',
    });
  if (query.plus_scope !== 'all')
    result.push({
      key: 'plus_scope',
      label: query.plus_scope === 'plus' ? '仅 Plus 账号' : '不含 Plus 账号',
      removeLabel: '清除 Plus 账号范围',
      title: '',
    });
  return result;
}
