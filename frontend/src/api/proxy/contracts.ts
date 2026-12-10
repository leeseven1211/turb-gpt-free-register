import type { TaskId } from '../taskIds';

export type ProxyRecordView = 'current' | 'history' | 'traffic';

/** 后端公开的固定字段投影；组件按显式允许列表渲染。 */
export interface ProxyRow {
  id?: TaskId;
  [key: string]: unknown;
}

export interface ProxyQuery {
  page: number;
  size: number;
  window: string;
  purpose: string;
  state: string;
  search: string;
}

export interface ProxyPage {
  items: ProxyRow[];
  count: number;
  total: number;
  limit: number;
  offset: number;
  has_more?: boolean;
  aggregate?: Record<string, number>;
}

export interface ProxySummary {
  ok?: boolean;
  total_bytes: number;
  today_bytes: number;
  today_request_count?: number;
  today_browser_count?: number;
  today_route_count?: number;
  purposes?: string[];
  lease_states?: string[];
  browser_states?: string[];
  [key: string]: unknown;
}

export interface ProxyPoolSnapshot {
  policy: Record<string, number>;
  counts: Record<string, number>;
  items?: ProxyRow[];
  country_pools?: ProxyRow[];
  waiting_local?: number;
  workers_local?: number;
  capacity_warning?: string | null;
  [key: string]: unknown;
}

export interface ProxyTrafficApi {
  page(view: ProxyRecordView, query: ProxyQuery, signal?: AbortSignal): Promise<ProxyPage>;
  summary(signal?: AbortSignal): Promise<ProxySummary>;
  pool(signal?: AbortSignal): Promise<ProxyPoolSnapshot | null>;
}
