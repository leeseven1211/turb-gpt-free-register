import { ApiError, request } from './client';
import type { components } from './dashboard-schema';

export type DashboardResponse = components['schemas']['DashboardResponse'];
export type CapabilitiesResponse = components['schemas']['CapabilitiesResponse'];
export type DailyRegistrationResponse = components['schemas']['DailyRegistrationData'];
export type DashboardEmailSource = components['schemas']['DashboardEmailSource'];
export type DashboardProxyLease = components['schemas']['DashboardProxyLease'];
export type DashboardRequest = (path: string, options?: RequestInit) => Promise<unknown>;
export type PendingCapabilities = () => Promise<unknown> | undefined;
export type RecentDataDays = 3 | 7 | 30;
export type DailyRegistrationQuery =
  | { recentDataDays: RecentDataDays; from?: never; to?: never }
  | { from?: string; to?: string; recentDataDays?: never };
export interface DashboardApi {
  dashboard(signal?: AbortSignal): Promise<DashboardResponse>;
  capabilities(signal?: AbortSignal): Promise<CapabilitiesResponse>;
  registrationDaily?(
    query?: DailyRegistrationQuery,
    signal?: AbortSignal,
  ): Promise<DailyRegistrationResponse>;
}

async function waitForSharedCapabilities(pending: Promise<unknown>, signal?: AbortSignal): Promise<unknown> {
  if (!signal) return pending;
  signal.throwIfAborted();
  let cancel!: () => void;
  const cancelled = new Promise<never>((_resolve, reject) => {
    cancel = () => reject(signal.reason);
    signal.addEventListener('abort', cancel, { once: true });
  });
  try {
    return await Promise.race([pending, cancelled]);
  } finally {
    signal.removeEventListener('abort', cancel);
  }
}

export function createDashboardApi(
  send: DashboardRequest = (path, options) => request(path, options),
  pendingCapabilities?: PendingCapabilities,
): DashboardApi {
  const get = <T>(path: string, signal?: AbortSignal) =>
    send(path, signal ? { signal } : undefined) as Promise<T>;
  return {
    dashboard: (signal) => get('/api/dashboard', signal),
    registrationDaily: (query, signal) => {
      const params = new URLSearchParams();
      if (query?.recentDataDays !== undefined) params.set('recent_data_days', String(query.recentDataDays));
      else {
        if (query?.from) params.set('date_from', query.from);
        if (query?.to) params.set('date_to', query.to);
      }
      const suffix = params.toString() ? `?${params.toString()}` : '';
      return get(`/api/dashboard/registration-daily${suffix}`, signal);
    },
    async capabilities(signal) {
      const pending = pendingCapabilities?.();
      if (!pending) return get('/api/capabilities', signal);
      const result = await waitForSharedCapabilities(pending, signal);
      if (result === null || typeof result !== 'object' || !('ok' in result) || result.ok !== true) {
        throw new ApiError('能力检查返回无效数据', 200);
      }
      return result as CapabilitiesResponse;
    },
  };
}
