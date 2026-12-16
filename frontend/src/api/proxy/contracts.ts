import type { components } from '../proxy-schema';

export type ProxyRecordView = 'current' | 'history' | 'traffic';

/** 后端公开的固定字段投影；组件按显式允许列表渲染。 */
export type ProxyRow = components['schemas']['ProxyRow'];

export interface ProxyQuery {
  page: number;
  size: number;
  window: string;
  purpose: string;
  state: string;
  search: string;
}

export type ProxyPage = Omit<components['schemas']['ProxyPageResponse'], 'ok' | 'view'>;

export type ProxySummary = components['schemas']['ProxySummary'];

export type ProxyPoolSnapshot = components['schemas']['ProxyPoolSnapshot'];

export interface ProxyTrafficApi {
  page(view: ProxyRecordView, query: ProxyQuery, signal?: AbortSignal): Promise<ProxyPage>;
  summary(signal?: AbortSignal): Promise<ProxySummary>;
  pool(signal?: AbortSignal): Promise<ProxyPoolSnapshot | null>;
}
